"""CRUD operations for the NDR Rescue platform."""

import uuid
import hashlib
from typing import Optional, Dict, Any, List, Tuple

from .session import (
    get_connection,
    now_iso,
    _row_to_dict,
    _json_dump,
    _json_load,
)


# ---------------------------------------------------------------------------
# Conversations
# ---------------------------------------------------------------------------

def create_conversation(
    ndr_id: str,
    awb: str,
    language: str = "en",
    reason_code: Optional[str] = None,
) -> str:
    conversation_id = str(uuid.uuid4())
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO conversations (
            conversation_id, ndr_id, awb, language, reason_code,
            status, outcome, workflow_stage, collected_info,
            proposed_action, confirmed_action, tms_write_status,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, 'active', NULL, 'greeting', '{}', '{}', '{}', 'pending', ?, ?)
        """,
        (
            conversation_id,
            ndr_id,
            awb,
            language,
            reason_code,
            now_iso(),
            now_iso(),
        ),
    )
    conn.commit()
    conn.close()
    return conversation_id


def get_conversation(conversation_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT * FROM conversations WHERE conversation_id = ?
        """,
        (conversation_id,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    data = _row_to_dict(row)
    data["collected_info"] = _json_load(data.get("collected_info"), {})
    data["proposed_action"] = _json_load(data.get("proposed_action"), {})
    data["confirmed_action"] = _json_load(data.get("confirmed_action"), {})
    return data


def get_conversation_by_awb(awb: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT * FROM conversations WHERE awb = ? ORDER BY created_at DESC LIMIT 1
        """,
        (awb,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    data = _row_to_dict(row)
    data["collected_info"] = _json_load(data.get("collected_info"), {})
    data["proposed_action"] = _json_load(data.get("proposed_action"), {})
    data["confirmed_action"] = _json_load(data.get("confirmed_action"), {})
    return data


def list_conversations(
    status: Optional[str] = None,
    reason: Optional[str] = None,
    language: Optional[str] = None,
    brand: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    conn = get_connection()
    query = """
        SELECT c.*, n.reason_code, n.brand
        FROM conversations c
        LEFT JOIN ndr_events n ON c.ndr_id = n.ndr_id
        WHERE 1=1
    """
    params: List[Any] = []
    if status:
        query += " AND c.status = ?"
        params.append(status)
    if reason:
        query += " AND n.reason_code = ?"
        params.append(reason)
    if language:
        query += " AND c.language = ?"
        params.append(language)
    if brand:
        query += " AND n.brand = ?"
        params.append(brand)
    if date_from:
        query += " AND c.created_at >= ?"
        params.append(date_from)
    if date_to:
        query += " AND c.created_at <= ?"
        params.append(date_to)
    query += " ORDER BY c.created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = conn.execute(query, params).fetchall()
    conn.close()
    results = []
    for row in rows:
        data = _row_to_dict(row)
        data["collected_info"] = _json_load(data.get("collected_info"), {})
        data["proposed_action"] = _json_load(data.get("proposed_action"), {})
        data["confirmed_action"] = _json_load(data.get("confirmed_action"), {})
        results.append(data)
    return results


def update_conversation(
    conversation_id: str,
    **fields: Any,
) -> None:
    if not fields:
        return
    allowed = {
        "language", "status", "outcome", "workflow_stage",
        "collected_info", "proposed_action", "confirmed_action",
        "tms_write_status", "resolution_timestamp",
        "human_takeover", "taken_over_by", "opted_out",
    }
    sets = []
    params: List[Any] = []
    for key, value in fields.items():
        if key not in allowed:
            continue
        if key in ("collected_info", "proposed_action", "confirmed_action"):
            value = _json_dump(value)
        sets.append(f"{key} = ?")
        params.append(value)
    if not sets:
        return
    sets.append("updated_at = ?")
    params.append(now_iso())
    params.append(conversation_id)
    conn = get_connection()
    conn.execute(
        f"UPDATE conversations SET {', '.join(sets)} WHERE conversation_id = ?",
        params,
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

def save_message(
    conversation_id: str,
    sender: str,
    message: str,
    language_detected: Optional[str] = None,
) -> int:
    conn = get_connection()
    # Ensure message is a string, not a tuple
    if not isinstance(message, str):
        message = str(message)
    cur = conn.execute(
        """
        INSERT INTO messages (conversation_id, sender, message, language_detected, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (conversation_id, sender, message, language_detected, now_iso()),
    )
    message_id = cur.lastrowid
    conn.commit()
    conn.close()
    return message_id


def get_messages(conversation_id: str) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM messages WHERE conversation_id = ?
        ORDER BY created_at ASC, id ASC
        """,
        (conversation_id,),
    ).fetchall()
    conn.close()
    return [_row_to_dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Event timeline
# ---------------------------------------------------------------------------

def add_timeline_event(
    awb: str,
    event_type: str,
    description: str,
    conversation_id: Optional[str] = None,
    write_status: str = "pending",
    metadata: Optional[Dict[str, Any]] = None,
) -> int:
    conn = get_connection()
    # Ensure description is a string (not a tuple)
    if not isinstance(description, str):
        description = str(description)
    cur = conn.execute(
        """
        INSERT INTO event_timeline (awb, conversation_id, event_type, description, write_status, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            awb,
            conversation_id,
            event_type,
            description,
            write_status,
            _json_dump(metadata if metadata is not None else {}),
            now_iso(),
        ),
    )
    event_id = cur.lastrowid
    conn.commit()
    conn.close()
    return event_id


def get_timeline(awb: str) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM event_timeline WHERE awb = ?
        ORDER BY created_at ASC, id ASC
        """,
        (awb,),
    ).fetchall()
    conn.close()
    return [_row_to_dict(row) for row in rows]


def update_timeline_write_status(event_id: int, status: str) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE event_timeline SET write_status = ? WHERE id = ?",
        (status, event_id),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Write attempts (idempotency tracking)
# ---------------------------------------------------------------------------

def record_write_attempt(
    conversation_id: Optional[str],
    awb: str,
    idempotency_key: str,
    endpoint: str,
    payload: Dict[str, Any],
    status: str,
    response: Optional[Dict[str, Any]] = None,
) -> int:
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO write_attempts (conversation_id, awb, idempotency_key, endpoint, payload, status, response, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            conversation_id,
            awb,
            idempotency_key,
            endpoint,
            _json_dump(payload),
            status,
            _json_dump(response if response is not None else {}),
            now_iso(),
        ),
    )
    attempt_id = cur.lastrowid
    conn.commit()
    conn.close()
    return attempt_id


def get_write_attempt_by_key(idempotency_key: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT * FROM write_attempts WHERE idempotency_key = ?
        ORDER BY created_at DESC LIMIT 1
        """,
        (idempotency_key,),
    ).fetchone()
    conn.close()
    return _row_to_dict(row)


# ---------------------------------------------------------------------------
# Opt-outs
# ---------------------------------------------------------------------------

def hash_phone(phone: str) -> str:
    return hashlib.sha256(phone.encode("utf-8")).hexdigest()


def record_opt_out(
    phone: str,
    awb: str,
    conversation_id: Optional[str] = None,
) -> int:
    phone_hash = hash_phone(phone)
    conn = get_connection()
    # Avoid duplicates
    existing = conn.execute(
        "SELECT id FROM opt_outs WHERE phone_hash = ? AND awb = ?",
        (phone_hash, awb),
    ).fetchone()
    if existing:
        conn.close()
        return int(existing["id"])
    cur = conn.execute(
        """
        INSERT INTO opt_outs (phone_hash, awb, conversation_id, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (phone_hash, awb, conversation_id, now_iso()),
    )
    opt_out_id = cur.lastrowid
    conn.commit()
    conn.close()
    return opt_out_id


def is_opted_out(phone: str, awb: str) -> bool:
    phone_hash = hash_phone(phone)
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM opt_outs WHERE phone_hash = ? AND awb = ?",
        (phone_hash, awb),
    ).fetchone()
    conn.close()
    return row is not None


# ---------------------------------------------------------------------------
# NDR events
# ---------------------------------------------------------------------------

def get_ndr_by_awb(awb: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM ndr_events WHERE awb = ? LIMIT 1",
        (awb,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    data = _row_to_dict(row)
    data["raw_data"] = _json_load(data.get("raw_data"), {})
    return data


def upsert_ndr_event(event: Dict[str, Any]) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT OR IGNORE INTO ndr_events (
            ndr_id, awb, brand, reason_code, courier_remark,
            attempt_no, attempted_at, payment_mode, cod_amount, raw_data
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event.get("ndr_id"),
            event.get("awb"),
            event.get("brand"),
            event.get("reason_code"),
            event.get("courier_remark"),
            event.get("attempt_no"),
            event.get("attempted_at"),
            event.get("payment_mode"),
            event.get("cod_amount"),
            _json_dump(event),
        ),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Brand configuration
# ---------------------------------------------------------------------------

def get_brand_config(brand: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM brand_config WHERE brand = ?",
        (brand,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    data = _row_to_dict(row)
    for field in ("languages", "permitted_actions"):
        data[field] = _json_load(data.get(field), [])
    return data


def upsert_brand_config(
    brand: str,
    tone: str = "polite",
    languages: Optional[List[str]] = None,
    preferred_script: str = "native",
    permitted_actions: Optional[List[str]] = None,
    voice_preference: str = "Shivani",
    tts_language: str = "en-IN",
    outbound_calling_enabled: bool = False,
) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO brand_config (
            brand, tone, languages, preferred_script, permitted_actions,
            voice_preference, tts_language, outbound_calling_enabled,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(brand) DO UPDATE SET
            tone = excluded.tone,
            languages = excluded.languages,
            preferred_script = excluded.preferred_script,
            permitted_actions = excluded.permitted_actions,
            voice_preference = excluded.voice_preference,
            tts_language = excluded.tts_language,
            outbound_calling_enabled = excluded.outbound_calling_enabled,
            updated_at = excluded.updated_at
        """,
        (
            brand,
            tone,
            _json_dump(languages if languages is not None else ["en", "hi", "hinglish", "ta"]),
            preferred_script,
            _json_dump(permitted_actions if permitted_actions is not None else ["reattempt", "address_update", "convert_to_prepaid", "rto", "opt_out"]),
            voice_preference,
            tts_language,
            1 if outbound_calling_enabled else 0,
            now_iso(),
            now_iso(),
        ),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Call logs
# ---------------------------------------------------------------------------

def record_call_log(
    conversation_id: Optional[str],
    awb: str,
    phone_masked: str,
    call_status: str,
    call_type: str = "outbound",
    duration_seconds: Optional[int] = None,
    transcript: Optional[str] = None,
    outcome: Optional[str] = None,
    error: Optional[str] = None,
) -> int:
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO call_logs (
            conversation_id, awb, phone_masked, call_status, call_type,
            duration_seconds, transcript, outcome, error, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            conversation_id,
            awb,
            phone_masked,
            call_status,
            call_type,
            duration_seconds,
            transcript,
            outcome,
            error,
            now_iso(),
        ),
    )
    call_id = cur.lastrowid
    conn.commit()
    conn.close()
    return call_id


def get_call_logs(
    awb: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    conn = get_connection()
    query = "SELECT * FROM call_logs WHERE 1=1"
    params: List[Any] = []
    if awb:
        query += " AND awb = ?"
        params.append(awb)
    if status:
        query += " AND call_status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [_row_to_dict(row) for row in rows]


def has_recent_call(awb: str, within_minutes: int = 60) -> bool:
    """Check if a call was recently attempted for this AWB (prevent duplicates)."""
    from datetime import datetime, timezone, timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=within_minutes)).isoformat()
    conn = get_connection()
    row = conn.execute(
        """
        SELECT id FROM call_logs
        WHERE awb = ? AND created_at >= ?
        ORDER BY created_at DESC LIMIT 1
        """,
        (awb, cutoff),
    ).fetchone()
    conn.close()
    return row is not None
