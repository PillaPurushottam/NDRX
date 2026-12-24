"""Operational API routes for the operations console."""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ...database import crud
from ...agents.orchestrator import orchestrator
from ...integrations.tms import TmsClient, TmsError
from ...config import settings

router = APIRouter()


# ---------------------------------------------------------------------------
# NDR list with filters
# ---------------------------------------------------------------------------

@router.get("/ndrs")
def list_ndrs(
    status: Optional[str] = Query(None),
    reason: Optional[str] = Query(None),
    language: Optional[str] = Query(None),
    brand: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
):
    conversations = crud.list_conversations(
        status=status,
        reason=reason,
        language=language,
        brand=brand,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return {"conversations": conversations, "limit": limit, "offset": offset}


# ---------------------------------------------------------------------------
# Conversation details
# ---------------------------------------------------------------------------

@router.get("/conversations/{conversation_id}")
def get_conversation_details(conversation_id: str):
    conversation = crud.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = crud.get_messages(conversation_id)
    # Attach shipment info via NDR
    shipment = crud.get_ndr_by_awb(conversation["awb"])
    timeline = crud.get_timeline(conversation["awb"])
    return {
        "conversation": conversation,
        "messages": messages,
        "shipment": shipment,
        "timeline": timeline,
    }


# ---------------------------------------------------------------------------
# Metrics (overview dashboard)
# ---------------------------------------------------------------------------

@router.get("/metrics/overview")
def overview_metrics():
    conversations = crud.list_conversations(limit=10000)
    total = len(conversations)
    resolved = sum(1 for c in conversations if c.get("status") == "resolved")
    contacted = sum(1 for c in conversations if c.get("status") in ("resolved", "active", "collecting"))
    pending = sum(1 for c in conversations if c.get("status") == "active")
    escalated = sum(1 for c in conversations if c.get("human_takeover"))
    rto = sum(1 for c in conversations if (c.get("outcome") or "") == "rto")
    rescued = sum(1 for c in conversations if (c.get("outcome") or "") in ("reattempt", "address_update", "prepaid"))
    rescue_pct = round((rescued / total * 100), 2) if total else 0.0

    # Median resolution time (minutes) from created_at to resolution_timestamp
    from datetime import datetime
    resolution_times = []
    for c in conversations:
        if c.get("resolution_timestamp") and c.get("created_at"):
            try:
                t0 = datetime.fromisoformat(c["created_at"])
                t1 = datetime.fromisoformat(c["resolution_timestamp"])
                resolution_times.append((t1 - t0).total_seconds() / 60.0)
            except Exception:
                pass
    resolution_times.sort()
    median_resolution = resolution_times[len(resolution_times) // 2] if resolution_times else 0.0

    return {
        "total_ndrs": total,
        "contacted": contacted,
        "resolved": resolved,
        "rescued": rescued,
        "pending": pending,
        "escalated": escalated,
        "rto_decisions": rto,
        "rescue_percentage": rescue_pct,
        "median_resolution_minutes": round(median_resolution, 2),
    }


# ---------------------------------------------------------------------------
# Human takeover
# ---------------------------------------------------------------------------

class TakeoverRequest(BaseModel):
    operator: str


@router.post("/conversations/{conversation_id}/takeover")
def take_over(conversation_id: str, req: TakeoverRequest):
    conversation = crud.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    crud.update_conversation(
        conversation_id,
        human_takeover=1,
        taken_over_by=req.operator,
        status="active",
    )
    crud.add_timeline_event(
        awb=conversation["awb"],
        conversation_id=conversation_id,
        event_type="human_takeover",
        description=f"Operator {req.operator} took over",
        write_status="success",
    )
    return {"status": "taken_over", "operator": req.operator}


class ManualMessageRequest(BaseModel):
    operator: str
    text: str


@router.post("/conversations/{conversation_id}/manual-message")
def send_manual_message(conversation_id: str, req: ManualMessageRequest):
    conversation = crud.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    crud.save_message(conversation_id, "operator", req.text)
    crud.add_timeline_event(
        awb=conversation["awb"],
        conversation_id=conversation_id,
        event_type="operator_message",
        description=req.text[:200],
        write_status="success",
    )
    return {"status": "message_sent"}


class ResolveRequest(BaseModel):
    operator: str
    outcome: str


@router.post("/conversations/{conversation_id}/resolve")
def resolve_conversation(conversation_id: str, req: ResolveRequest):
    conversation = crud.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    crud.update_conversation(
        conversation_id,
        status="resolved",
        outcome=req.outcome,
        human_takeover=0,
        taken_over_by=None,
        resolution_timestamp=None,
    )
    crud.add_timeline_event(
        awb=conversation["awb"],
        conversation_id=conversation_id,
        event_type="resolved_by_operator",
        description=f"Resolved by {req.operator}: {req.outcome}",
        write_status="success",
    )
    return {"status": "resolved", "outcome": req.outcome}


@router.post("/conversations/{conversation_id}/return-to-automation")
def return_to_automation(conversation_id: str, req: TakeoverRequest):
    conversation = crud.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    crud.update_conversation(
        conversation_id,
        human_takeover=0,
        taken_over_by=None,
        status="active",
    )
    crud.add_timeline_event(
        awb=conversation["awb"],
        conversation_id=conversation_id,
        event_type="return_to_automation",
        description=f"Returned to automation by {req.operator}",
        write_status="success",
    )
    return {"status": "returned_to_automation"}


# ---------------------------------------------------------------------------
# Webhook processing (Priority 10)
# ---------------------------------------------------------------------------

class WebhookRegisterRequest(BaseModel):
    url: str


@router.post("/webhooks/register")
def register_webhook(req: WebhookRegisterRequest):
    """Register a webhook URL with the TMS sandbox for ndr.created events."""
    try:
        client = TmsClient(api_key=settings.tms_api_key)
        result = client._post_json("/v1/webhooks", payload={"url": req.url})
        return {"status": "registered", "result": result}
    except TmsError as exc:
        raise HTTPException(status_code=502, detail=f"TMS error: {exc}")


@router.post("/webhooks/ndr")
def webhook_ndr_created(payload: Dict[str, Any]):
    """Receive NDR webhook events from TMS and create conversations automatically.

    Webhooks can be dropped by the sandbox, so polling remains the primary
    sync mechanism. This endpoint provides an additional fast path.
    """
    event_type = payload.get("event_type", "")
    data = payload.get("data", {})

    if event_type != "ndr.created":
        return {"status": "ignored", "event_type": event_type}

    awb = data.get("awb")
    if not awb:
        raise HTTPException(status_code=400, detail="Missing AWB in webhook payload")

    # Check if conversation already exists for this AWB
    existing = crud.get_conversation_by_awb(awb)
    if existing:
        return {"status": "already_exists", "conversation_id": existing["conversation_id"]}

    # Persist the NDR event
    crud.upsert_ndr_event(data)

    # Auto-start a conversation
    result = orchestrator.start_conversation(awb)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    return {
        "status": "created",
        "conversation_id": result["conversation_id"],
        "awb": awb,
    }
