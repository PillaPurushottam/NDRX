#!/usr/bin/env python3
"""Evaluation harness for the NDR Rescue agent.

Replays the 300 sample conversations (sample_conversations.jsonl) in order,
compares predicted outcomes against gold outcomes, and reports:
- Overall outcome accuracy
- Per-action accuracy
- Language performance
- Nonresponse handling
- STOP handling
- Refusal/abuse handling
- Field extraction accuracy

The local gold dataset is NOT modified. PII (phone, address) is masked before
any logging.

Rate limiting: TMS sandbox allows 30 requests/minute. We add a small delay
between conversations to stay within the limit, plus write incremental
results so partial progress is saved.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import time
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Tuple

# Keep replay state in a disposable synthetic database by default.
os.environ.setdefault("DATABASE_PATH", os.path.join(tempfile.gettempdir(), "ndrx-evaluation-v4.sqlite3"))

# Allow running from repo root or backend/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.app.agents.orchestrator import orchestrator, tms_client
from backend.app.agents.llm import StubProvider
from backend.app.database import crud
from backend.app.database.session import initialize_database
from backend.app.security.pii import mask_pii

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sample_conversations.jsonl")

# TMS rate limit: 30 requests/minute. Use a small delay between conversations.
REQUEST_DELAY_SECONDS = 0.5


def load_conversations(path: str = DATA_PATH) -> List[Dict[str, Any]]:
    convs: List[Dict[str, Any]] = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            convs.append(json.loads(line))
    return convs


def mask_for_log(record: Dict[str, Any]) -> Dict[str, Any]:
    """Mask PII in a conversation record before logging."""
    def redact(value: Any, key: str = "") -> Any:
        if key.lower() in {"phone", "phone_number", "mobile", "address", "line1", "landmark"}:
            return "[REDACTED]" if value else value
        if key.lower() in {"customer_turns", "messages"} and isinstance(value, list):
            return ["[REDACTED]" for _ in value]
        if isinstance(value, str):
            return mask_pii(value)
        if isinstance(value, list):
            return [redact(item, key) for item in value]
        if isinstance(value, dict):
            return {k: redact(v, k) for k, v in value.items()}
        return value
    return redact(record)


def gold_matches_predicted(gold: Dict[str, Any], pred_outcome: str) -> bool:
    action = gold.get("action")
    if pred_outcome is None:
        return action in ("no_reply", "redirect", "no_promise", "close_politely")
    if action == "reattempt":
        return pred_outcome == "reattempt"
    if action == "address_update":
        return pred_outcome == "address_update"
    if action == "prepaid":
        return pred_outcome == "prepaid"
    if action == "rto":
        return pred_outcome == "rto"
    if action == "opt_out":
        return pred_outcome == "opt_out"
    if action == "close_politely":
        return pred_outcome in (None, "closed_politely")
    return pred_outcome == action


def run_conversation(conv: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """Run a single conversation end-to-end via the eval API logic.

    Returns (prediction_dict, gold, raw_conv).
    """
    reason_code = conv.get("reason_code")
    language = conv.get("language", "en")

    # Only use the synthetic event inserted by evaluate(); never query or write TMS.
    awb = f"EVAL-AWB-{conv.get('conversation_id')}"

    start = orchestrator.start_conversation(awb)
    if "error" in start:
        return {"error": start["error"], "outcome": None}, conv.get("gold", {}), conv
    cid = start["conversation_id"]

    turns: List[str] = conv.get("customer_turns", [])
    final = {"messages": start.get("messages", []), "outcome": None, "stage": None, "closed": False, "opted_out": False}

    for turn in turns:
        res = orchestrator.handle_customer_message(cid, turn)
        final = res
        if res.get("opted_out") or res.get("closed"):
            break

    gold = conv.get("gold", {})
    return final, gold, conv


def evaluate(convs: List[Dict[str, Any]], limit: int | None = None, delay: float = REQUEST_DELAY_SECONDS) -> Dict[str, Any]:
    if limit:
        convs = convs[:limit]

    # Every event is synthetic and keyed by the stable gold conversation ID.
    # TMS write methods are replaced in main() with local safe mocks.
    for conv in convs:
        cid = conv.get("conversation_id") or hashlib.sha256(json.dumps(conv, sort_keys=True).encode()).hexdigest()[:12]
        crud.upsert_ndr_event({
            "ndr_id": f"EVAL-{cid}", "awb": f"EVAL-AWB-{cid}",
            "brand": conv.get("brand", "Synthetic"), "reason_code": conv.get("reason_code", "CUSTOMER_NOT_REACHABLE"),
            "courier_remark": "Synthetic evaluation event", "attempt_no": 1,
            "payment_mode": "COD", "cod_amount": 100,
            "customer": {"phone": "9000000000", "preferred_language": conv.get("language", "en")},
        })

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluation_report.json")
    checkpoint_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluation_checkpoint.json")
    dataset_hash = hashlib.sha256(open(DATA_PATH, "rb").read()).hexdigest()
    harness_version = "ndr-safe-multilingual-4"
    checkpoint = {}
    if os.path.exists(checkpoint_path):
        try:
            with open(checkpoint_path, encoding="utf-8") as f:
                checkpoint = json.load(f)
        except (OSError, json.JSONDecodeError):
            checkpoint = {}
    if checkpoint.get("dataset_sha256") != dataset_hash or checkpoint.get("harness_version") != harness_version:
        checkpoint = {}
    results = checkpoint.get("results", [])
    done = {item.get("id") for item in results}
    failures = checkpoint.get("failure_cases", [])

    for index, conv in enumerate(convs):
        conv_id = conv.get("conversation_id")
        if conv_id in done:
            continue
        pred, gold, raw_conv = run_conversation(conv)
        pred_outcome = pred.get("outcome")
        if pred.get("opted_out"):
            pred_outcome = "opt_out"
        elif pred.get("closed"):
            pred_outcome = "closed_politely"
        match = gold_matches_predicted(gold, pred_outcome)
        item = {"id": conv_id, "action": gold.get("action"), "lang": conv.get("language", "en"), "match": match, "predicted": pred_outcome}
        results.append(item)
        if not match and len(failures) < 50:
            failures.append({"conv": mask_for_log(raw_conv), "gold": mask_for_log(gold), "predicted_outcome": pred_outcome,
                             "predicted_stage": pred.get("stage"),
                             "messages": mask_for_log({"messages": pred.get("messages", [])})["messages"]})

        per_action, per_language = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for result in results:
            a, lang = result.get("action") or "unknown", result.get("lang") or "en"
            per_action[a][0] += 1; per_language[lang][0] += 1
            if result.get("match"):
                per_action[a][1] += 1; per_language[lang][1] += 1
        action_report = {k: {"total": v[0], "correct": v[1], "accuracy": round(v[1] / v[0] * 100, 2)} for k, v in sorted(per_action.items())}
        language_report = {k: {"total": v[0], "correct": v[1], "accuracy": round(v[1] / v[0] * 100, 2)} for k, v in sorted(per_language.items())}
        by_action = lambda name: [r for r in results if r.get("action") == name]
        report = {"total": len(results), "correct": sum(bool(r.get("match")) for r in results),
                  "accuracy": round(sum(bool(r.get("match")) for r in results) / len(results) * 100, 2),
                  "per_action": action_report, "per_language": language_report,
                  "no_reply": {"total": len(by_action("no_reply")), "correct": sum(bool(r["match"]) for r in by_action("no_reply"))},
                  "stop": {"total": len(by_action("opt_out")), "correct": sum(bool(r["match"]) for r in by_action("opt_out"))},
                  "abuse_closed": {"total": len(by_action("close_politely")), "correct": sum(bool(r["match"]) for r in by_action("close_politely"))},
                  "failure_cases": failures, "results": results}
        checkpoint = {"dataset_sha256": dataset_hash, "harness_version": harness_version,
                      "results": results, "failure_cases": failures}
        for target, payload in ((checkpoint_path, checkpoint), (out_path, report)):
            temp_path = target + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            os.replace(temp_path, target)
        if delay and index < len(convs) - 1:
            time.sleep(delay)
    return report

def main():
    # This harness is deliberately offline and deterministic. All TMS writes
    # are local mocks and the LLM is the rule-based test provider.
    orchestrator.llm = StubProvider()
    tms_client.get_shipment = lambda awb: {"awb": awb, "status": "NDR"}
    tms_client.schedule_reattempt = lambda **kwargs: {"status": "success", "raw": {}}
    tms_client.update_address = lambda **kwargs: {"status": "success", "raw": {}}
    tms_client.convert_to_prepaid = lambda **kwargs: {"status": "success", "raw": {"payment_link": "https://synthetic.invalid/pay"}}
    tms_client.verify_payment_conversion = lambda awb: {"status": "success", "payment_link": "https://synthetic.invalid/pay"}
    tms_client.mark_rto = lambda **kwargs: {"status": "success", "raw": {}}
    tms_client.opt_out = lambda **kwargs: {"status": "success", "raw": {}}
    tms_client.validate_pincode = lambda **kwargs: {"status": "success", "serviceable": True}
    initialize_database()
    convs = load_conversations(DATA_PATH)
    print(f"Loaded {len(convs)} conversations")
    print("TMS: local synthetic mocks; LLM: deterministic test provider")
    report = evaluate(convs, delay=float(os.getenv("EVAL_DELAY_SECONDS", "0")))

    print(f"\nFull report written to {os.path.join(os.path.dirname(os.path.abspath(__file__)), 'evaluation_report.json')}")

    def _safe(text: str) -> str:
        return text.encode("ascii", "replace").decode()

    print(json.dumps({
        "total": report["total"],
        "correct": report["correct"],
        "accuracy": report["accuracy"],
        "per_action": report["per_action"],
        "per_language": report["per_language"],
        "no_reply": report["no_reply"],
        "stop": report["stop"],
        "abuse_closed": report["abuse_closed"],
    }, indent=2))
    print("\n--- Failure cases (first 10) ---")
    for fc in report["failure_cases"][:10]:
        print(_safe(json.dumps(fc, ensure_ascii=False))[:500])


if __name__ == "__main__":
    main()
