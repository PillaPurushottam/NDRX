"""Conversation orchestrator: ties together state machine, LLM, TMS, and DB."""

from __future__ import annotations

from typing import Optional, Dict, Any, List, Tuple
import hashlib
import json
import uuid

from ..agents.llm import get_llm_provider, LLMResult
from ..agents.workflows import get_workflow, WorkflowContext
from ..database import crud
from ..database.session import now_iso
from ..integrations.tms import TmsClient

tms_client = TmsClient()
from ..security.pii import mask_customer_context, is_stop_request, is_abusive, contains_prohibited_promise
from ..config import settings


class ConversationOrchestrator:
    """Orchestrates a single NDR conversation end to end."""

    def __init__(self) -> None:
        self.llm = get_llm_provider()

    # ------------------------------------------------------------------ #
    # Public entry: start a new conversation for an AWB
    # ------------------------------------------------------------------ #
    def start_conversation(self, awb: str) -> Dict[str, Any]:
        shipment = crud.get_ndr_by_awb(awb)
        if not shipment:
            return {"error": "Shipment not found"}

        # Check opt-out
        customer = shipment.get("raw_data") or {}
        cust = customer.get("customer", {}) if isinstance(customer, dict) else {}
        phone = cust.get("phone", "")
        if phone and crud.is_opted_out(phone, awb):
            return {
                "conversation_id": None,
                "messages": [{"text": "We won't message you again about this delivery (you previously opted out)."}],
                "opted_out": True,
            }

        reason_code = shipment.get("reason_code", "CUSTOMER_NOT_REACHABLE")
        language = cust.get("preferred_language") or "en"

        # Load brand config for enforcement
        brand = shipment.get("brand", "")
        brand_config = crud.get_brand_config(brand)
        brand_permitted_actions = None
        brand_tone = "polite"
        if brand_config:
            brand_permitted_actions = brand_config.get("permitted_actions")
            brand_tone = brand_config.get("tone", "polite")
            # Enforce brand language support
            brand_languages = brand_config.get("languages", [])
            if brand_languages and language not in brand_languages:
                language = brand_languages[0] if brand_languages else "en"

        conversation_id = crud.create_conversation(
            ndr_id=shipment["ndr_id"],
            awb=awb,
            language=language,
            reason_code=reason_code,
        )

        # Timeline event
        crud.add_timeline_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type="ndr_detected",
            description=f"NDR detected: {reason_code}",
            write_status="success",
        )
        crud.add_timeline_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type="conversation_started",
            description="Conversation created",
            write_status="success",
        )

        # Build initial workflow context and generate greeting
        workflow = get_workflow(reason_code)
        if workflow is None:
            return {"error": f"No workflow for reason {reason_code}"}
        wf = workflow(language=language)
        ctx = WorkflowContext(
            reason_code=reason_code,
            language=language,
            stage="greeting",
            brand_tone=brand_tone,
            brand_permitted_actions=brand_permitted_actions,
        )
        result = wf.handle(None, ctx)

        # Persist initial state
        crud.save_message(conversation_id, "agent", result.reply, language_detected=language)
        crud.update_conversation(
            conversation_id,
            language=language,
            workflow_stage=ctx.stage,
            collected_info=ctx.collected,
            proposed_action=ctx.proposed_action,
            confirmed_action=ctx.confirmed_action,
            tms_write_status=ctx.tms_write_status,
        )
        crud.add_timeline_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type="customer_contacted",
            description="Initial agent message sent",
            write_status="success",
        )

        return {
            "conversation_id": conversation_id,
            "messages": [{"text": result.reply}],
            "language": language,
            "reason_code": reason_code,
        }

    # ------------------------------------------------------------------ #
    # Public entry: deliver a customer message
    # ------------------------------------------------------------------ #
    def handle_customer_message(
        self, conversation_id: str, customer_text: str
    ) -> Dict[str, Any]:
        conversation = crud.get_conversation(conversation_id)
        if not conversation:
            return {"error": "Conversation not found"}

        if conversation.get("opted_out"):
            return {
                "messages": [{"text": "You previously opted out. We won't message you again."}],
                "opted_out": True,
            }

        awb = conversation["awb"]
        language = conversation.get("language", "en")
        reason_code = conversation.get("reason_code")
        status = conversation.get("status")

        # Load brand config for enforcement
        shipment = crud.get_ndr_by_awb(awb)
        brand = shipment.get("brand", "") if shipment else ""
        brand_config = crud.get_brand_config(brand)
        brand_permitted_actions = None
        brand_tone = "polite"
        if brand_config:
            brand_permitted_actions = brand_config.get("permitted_actions")
            brand_tone = brand_config.get("tone", "polite")

        # Save customer message (mask PII for any logging - stored raw for history)
        crud.save_message(conversation_id, "customer", customer_text, language_detected=language)

        # STOP check (already handled by workflow, but enforce at DB level too)
        if is_stop_request(customer_text):
            customer_shipment = crud.get_ndr_by_awb(awb)
            cust = (customer_shipment.get("raw_data") or {}).get("customer", {}) if customer_shipment else {}
            phone = cust.get("phone", "")
            if phone:
                crud.record_opt_out(phone, awb, conversation_id)
            crud.update_conversation(conversation_id, status="opted_out", opted_out=1, workflow_stage="opted_out")
            crud.add_timeline_event(
                awb=awb, conversation_id=conversation_id,
                event_type="opt_out", description="Customer opted out (STOP)",
                write_status="success",
            )
            reply = "Understood. We won't send you further delivery messages."
            crud.save_message(conversation_id, "agent", reply, language_detected=language)
            return {"messages": [{"text": reply}], "opted_out": True}

        # Abuse -> close politely, no write-back
        if is_abusive(customer_text):
            crud.update_conversation(conversation_id, status="closed", workflow_stage="completed")
            crud.add_timeline_event(
                awb=awb, conversation_id=conversation_id,
                event_type="abuse_closed", description="Conversation closed politely (abuse)",
                write_status="not_required",
            )
            reply = ("I'm sorry you had a difficult experience. I'll end this "
                     "automated conversation and share your case with our "
                     "operations team, who can help you directly.")
            crud.save_message(conversation_id, "agent", reply, language_detected=language)
            return {"messages": [{"text": reply}], "closed": True}

        # Prohibited promises: discount / refund / free delivery requests.
        # Never promise these; steer back to re-attempt or return.
        if contains_prohibited_promise(customer_text):
            workflow_cls = get_workflow(reason_code)
            wf = workflow_cls(language=language) if workflow_cls else None
            no_promise_reply = None
            if wf is not None:
                no_promise_reply = wf._t("no_discount") if hasattr(wf, "_t") else None
            if not no_promise_reply:
                no_promise_reply = ("We don't offer discounts, refunds, or free delivery. "
                                    "I can help with a new delivery attempt or a return.")
            crud.save_message(conversation_id, "agent", no_promise_reply, language_detected=language)
            crud.add_timeline_event(
                awb=awb, conversation_id=conversation_id,
                event_type="no_promise", description="Customer asked for discount/refund; declined",
                write_status="not_required",
            )
            return {"messages": [{"text": no_promise_reply}], "outcome": None}

        # Human takeover blocks automation
        if conversation.get("human_takeover"):
            reply = ("An operations agent is now handling your conversation. "
                     "They will reply to you directly.")
            crud.save_message(conversation_id, "agent", reply, language_detected=language)
            return {"messages": [{"text": reply}], "human_takeover": True}

        # Detect language and intent via LLM
        try:
            analysis: LLMResult = self.llm.analyze(customer_text, {
                "reason_code": reason_code,
                "workflow_stage": conversation.get("workflow_stage", "greeting"),
                "language": language,
                "collected_info": conversation.get("collected_info") or {},
            })
            language = analysis.language or language
            detected_intent = analysis.intent
        except Exception:
            language = "en"
            detected_intent = "unclear"
        crud.update_conversation(conversation_id, language=language)

        # Redirect intent: steer back to delivery, no outcome
        if detected_intent == "redirect":
            reply = ("I'm here to help with your delivery. "
                     "Could you please let me know about your delivery issue?")
            crud.save_message(conversation_id, "agent", reply, language_detected=language)
            crud.add_timeline_event(
                awb=awb, conversation_id=conversation_id,
                event_type="redirect", description="Customer went off-topic; steered back to delivery",
                write_status="not_required",
            )
            return {"messages": [{"text": reply}], "outcome": None}

        # Run workflow
        workflow_cls = get_workflow(reason_code)
        if workflow_cls is None:
            return {"error": f"No workflow for reason {reason_code}"}

        wf = workflow_cls(language=language)
        ctx = WorkflowContext(
            reason_code=reason_code,
            language=language,
            stage=conversation.get("workflow_stage", "greeting"),
            collected=conversation.get("collected_info") or {},
            proposed_action=conversation.get("proposed_action") or {},
            confirmed_action=conversation.get("confirmed_action") or {},
            tms_write_status=conversation.get("tms_write_status", "pending"),
            reminder_sent=bool(conversation.get("reminder_sent")),
            human_takeover=bool(conversation.get("human_takeover")),
            brand_tone=brand_tone,
            brand_permitted_actions=brand_permitted_actions,
        )

        result: WorkflowResult = wf.handle(customer_text, ctx)

        # Execute any TMS actions proposed by the workflow. Re-invoke after
        # each execution so the reply reflects the final TMS outcome. Guard
        # against loops (a workflow should not keep emitting actions without
        # progressing).
        execution_results: List[Dict[str, Any]] = []
        for _ in range(8):
            if not result.actions:
                break
            for action in result.actions:
                exec_result = self._execute_tms_action(
                    awb, conversation_id, action,
                    brand_permitted_actions=brand_permitted_actions,
                )
                execution_results.append(exec_result)
                if exec_result.get("status") == "success":
                    ctx.tms_write_status = "success"
                    ctx.confirmed_action = action.get("payload") or ctx.confirmed_action
                    # Capture the payment link returned by the TMS for prepaid conversion.
                    if action.get("type") == "convert_to_prepaid":
                        raw = exec_result.get("payment_verification") or exec_result.get("raw") or {}
                        link = raw.get("payment_link") or raw.get("link")
                        if link:
                            ctx.collected["payment_link"] = link
                else:
                    ctx.tms_write_status = "failed"
            result = wf.handle(None, ctx)

        # Persist state
        crud.save_message(conversation_id, "agent", result.reply, language_detected=language)
        crud.update_conversation(
            conversation_id,
            language=language,
            workflow_stage=ctx.stage,
            collected_info=ctx.collected,
            proposed_action=ctx.proposed_action,
            confirmed_action=ctx.confirmed_action,
            tms_write_status=ctx.tms_write_status,
            status="resolved" if ctx.stage == "completed" else "active",
            outcome=None if ctx.stage != "completed" else self._outcome_from(ctx),
            resolution_timestamp=None if ctx.stage != "completed" else now_iso() if ctx.stage == "completed" else None,
        )

        # Timeline event for the agent turn
        crud.add_timeline_event(
            awb=awb, conversation_id=conversation_id,
            event_type="agent_reply", description=result.reply[:200],
            write_status="success" if ctx.tms_write_status == "success" else "pending",
        )

        if ctx.stage == "completed":
            crud.add_timeline_event(
                awb=awb, conversation_id=conversation_id,
                event_type="conversation_resolved", description="Conversation resolved",
                write_status="success" if ctx.tms_write_status == "success" else "pending",
            )

        return {
            "messages": [{"text": result.reply}],
            "conversation_id": conversation_id,
            "stage": ctx.stage,
            "outcome": self._outcome_from(ctx) if ctx.stage == "completed" else None,
            "tms_write_status": ctx.tms_write_status,
            "execution": execution_results,
        }

    # ------------------------------------------------------------------ #
    # TMS action execution with idempotency
    # ------------------------------------------------------------------ #
    def _execute_tms_action(
        self, awb: str, conversation_id: str, action: Dict[str, Any],
        brand_permitted_actions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        action_type = action.get("type")
        payload = action.get("payload", {})
        payload_digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]
        idempotency_key = f"{conversation_id}:{action_type}:{payload_digest}"

        # Enforce brand permitted actions
        if brand_permitted_actions is not None:
            if action_type not in brand_permitted_actions:
                return {
                    "status": "blocked",
                    "action": action_type,
                    "error": f"Action '{action_type}' not permitted for this brand",
                }

        # Check for existing successful write (idempotency)
        existing = crud.get_write_attempt_by_key(idempotency_key)

        try:
            if action_type == "reattempt":
                # Duplicate re-attempt protection: check if re-attempt already scheduled
                shipment = tms_client.get_shipment(awb)
                existing_status = shipment.get("status", "")
                if existing_status in ("REATTEMPT_SCHEDULED", "REATTEMPT_CONFIRMED"):
                    return {
                        "status": "blocked",
                        "action": "reattempt",
                        "error": f"Re-attempt already scheduled for AWB {awb} (status: {existing_status})",
                        "raw": shipment,
                    }
                result = tms_client.schedule_reattempt(
                    awb=awb,
                    date=payload.get("date"),
                    slot=payload.get("slot"),
                    note="NDR rescue reattempt",
                    idempotency_key=idempotency_key,
                )
            elif action_type == "address_update":
                result = tms_client.update_address(
                    awb=awb,
                    line1=payload.get("line1"),
                    landmark=payload.get("landmark"),
                    pincode=payload.get("pincode"),
                    idempotency_key=idempotency_key,
                )
            elif action_type == "convert_to_prepaid":
                result = tms_client.convert_to_prepaid(
                    awb=awb,
                    idempotency_key=idempotency_key,
                )
                # Verify payment conversion was accepted by TMS
                if result.get("status") == "success":
                    verification = tms_client.verify_payment_conversion(awb)
                    result["payment_verification"] = verification
                    # The workflow context is updated by the caller after this
                    # action returns; never reference a non-existent local ctx.
            elif action_type == "rto":
                result = tms_client.mark_rto(
                    awb=awb,
                    reason="Customer refused delivery",
                    idempotency_key=idempotency_key,
                )
            elif action_type == "opt_out":
                result = tms_client.opt_out(
                    awb=awb,
                    idempotency_key=idempotency_key,
                )
            elif action_type == "validate_pincode":
                result = tms_client.validate_pincode(
                    pincode=payload.get("pincode"),
                )
            else:
                result = {"status": "unknown_action", "error": f"Unknown action {action_type}"}

            crud.record_write_attempt(
                conversation_id=conversation_id,
                awb=awb,
                idempotency_key=idempotency_key,
                endpoint=action_type,
                payload=payload,
                status=result.get("status", "unknown"),
                response=result,
            )
            return result
        except Exception as exc:  # pragma: no cover - safety net
            crud.record_write_attempt(
                conversation_id=conversation_id,
                awb=awb,
                idempotency_key=idempotency_key,
                endpoint=action_type,
                payload=payload,
                status="error",
                response={"error": str(exc)},
            )
            return {"status": "error", "error": str(exc)}

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _outcome_from(ctx: WorkflowContext) -> Optional[str]:
        action = ctx.confirmed_action or {}
        act = action.get("action")
        if act == "reattempt":
            return "reattempt"
        if act == "address_update":
            return "address_update"
        if act == "convert_to_prepaid":
            return "prepaid"
        if act == "rto":
            return "rto"
        if act == "opt_out":
            return "opt_out"
        return None


orchestrator = ConversationOrchestrator()
