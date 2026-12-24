"""Outbound voice call API routes (mock-safe; no real calls by default)."""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ...integrations.telephony import (
    outbound_calling_service,
    CallStatus,
    MockTelephonyAdapter,
    RealTelephonyAdapter,
    get_telephony_adapter,
)
from ...database import crud
from ...config import settings

router = APIRouter()


class OutboundCallRequest(BaseModel):
    awb: str
    phone: str  # masked or test number only; never a real customer number in dev
    conversation_id: Optional[str] = None
    language: Optional[str] = "en"


class CallResponse(BaseModel):
    call_id: str
    status: str
    phone_masked: str
    duration_seconds: Optional[int] = None
    transcript: Optional[str] = None
    error: Optional[str] = None
    allowed: bool
    reason: str


@router.post("/calls/outbound", response_model=CallResponse)
def initiate_outbound_call(req: OutboundCallRequest) -> CallResponse:
    """Initiate an outbound voice call (mock-safe by default).

    In development mode, this uses a simulated telephony adapter and never
    contacts a real phone number. Real outbound calling requires
    OUTBOUND_CALLS_ENABLED=true and an explicit production deployment.
    """
    allowed, reason = outbound_calling_service.should_call(
        phone=req.phone,
        awb=req.awb,
        conversation_id=req.conversation_id,
    )
    if not allowed:
        return CallResponse(
            call_id="",
            status=CallStatus.BLOCKED,
            phone_masked=req.phone[:2] + "******" + req.phone[-2:] if req.phone and len(req.phone) > 4 else "****",
            allowed=False,
            reason=reason,
        )

    result = outbound_calling_service.initiate_outbound_call(
        phone=req.phone,
        awb=req.awb,
        conversation_id=req.conversation_id,
        language=req.language,
    )
    return CallResponse(
        call_id=result.call_id,
        status=result.status,
        phone_masked=result.phone_masked,
        duration_seconds=result.duration_seconds,
        transcript=result.transcript,
        error=result.error,
        allowed=True,
        reason=reason,
    )


@router.get("/calls")
def list_call_logs(
    awb: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """List outbound call logs."""
    logs = crud.get_call_logs(awb=awb, status=status, limit=limit, offset=offset)
    return {"calls": logs, "limit": limit, "offset": offset}


@router.get("/calls/status")
def call_service_status() -> Dict[str, Any]:
    """Report the outbound calling service configuration."""
    adapter = get_telephony_adapter()
    return {
        "outbound_calls_enabled": settings.outbound_calls_enabled,
        "calling_hours": {
            "start": settings.outbound_call_start_hour,
            "end": settings.outbound_call_end_hour,
        },
        "adapter": type(adapter).__name__,
        "adapter_available": adapter.is_available(),
        "max_retries": settings.outbound_call_max_retries,
        "warning": "Real outbound calling is disabled in development.",
    }
