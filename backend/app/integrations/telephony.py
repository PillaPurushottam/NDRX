"""Outbound voice calling service.

IMPORTANT SAFETY: Outbound calls are DISABLED by default
(OUTBOUND_CALLS_ENABLED=false). A mock telephony provider is used for all
development and testing. No real customer is ever contacted.

A real telephony adapter interface is defined but remains inactive until
explicitly authorized for production deployment.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Optional, Dict, Any, List
from enum import Enum

from ..config import settings
from ..database import crud


class CallStatus(str, Enum):
    QUEUED = "queued"
    INITIATED = "initiated"
    RINGING = "ringing"
    ANSWERED = "answered"
    COMPLETED = "completed"
    FAILED = "failed"
    BUSY = "busy"
    NO_ANSWER = "no_answer"
    BLOCKED = "blocked"  # STOP/opt-out or calling-hours restriction


class TelephonyProvider(str, Enum):
    MOCK = "mock"
    REAL = "real"


@dataclass
class CallResult:
    call_id: str
    status: CallStatus
    phone_masked: str
    duration_seconds: Optional[int] = None
    transcript: Optional[str] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class TelephonyAdapter:
    """Abstract telephony provider. Implement real providers here."""

    def initiate_call(self, phone: str, awb: str, conversation_id: Optional[str]) -> CallResult:
        raise NotImplementedError

    def is_available(self) -> bool:
        raise NotImplementedError


class MockTelephonyAdapter(TelephonyAdapter):
    """Simulates outbound voice calls. Never contacts a real phone number."""

    def initiate_call(
        self,
        phone: str,
        awb: str,
        conversation_id: Optional[str] = None,
    ) -> CallResult:
        call_id = str(uuid.uuid4())
        # Mask the phone for logging only
        masked = phone[:2] + "******" + phone[-2:] if phone and len(phone) > 4 else "****"
        return CallResult(
            call_id=call_id,
            status=CallStatus.ANSWERED,
            phone_masked=masked,
            duration_seconds=45,
            transcript=None,  # Filled in by STT after the call
            metadata={"simulated": True, "awb": awb},
        )

    def is_available(self) -> bool:
        return True


class RealTelephonyAdapter(TelephonyAdapter):
    """Real telephony adapter (Gnani telephony or other provider).

    INACTIVE: Gnani does not expose an outbound telephony API in its public
    documentation (STT/TTS/LLM only). A separate telephony provider would be
    required. This adapter remains unused unless OUTBOUND_CALLS_ENABLED=true
    and a real provider is configured.
    """

    def initiate_call(
        self,
        phone: str,
        awb: str,
        conversation_id: Optional[str] = None,
    ) -> CallResult:
        raise RuntimeError(
            "Real outbound telephony is not configured. "
            "Set OUTBOUND_CALLS_ENABLED=false for development."
        )

    def is_available(self) -> bool:
        return False


def get_telephony_adapter() -> TelephonyAdapter:
    """Return the mock adapter (safe default). Real adapters are never auto-selected."""
    return MockTelephonyAdapter()


class OutboundCallingService:
    """Manages the outbound call queue with safety restrictions."""

    def __init__(self) -> None:
        self.adapter = get_telephony_adapter()

    def _mask_phone(self, phone: str) -> str:
        if not phone or len(phone) < 4:
            return "****"
        return phone[:2] + "******" + phone[-2:]

    def _within_calling_hours(self) -> bool:
        now = datetime.now().time()
        start = time(settings.outbound_call_start_hour, 0)
        end = time(settings.outbound_call_end_hour, 0)
        return start <= now <= end

    def _is_opted_out(self, phone: str, awb: str) -> bool:
        return crud.is_opted_out(phone, awb)

    def should_call(
        self,
        phone: str,
        awb: str,
        conversation_id: Optional[str] = None,
    ) -> tuple[bool, str]:
        """Decide whether an outbound call is permitted. Returns (allowed, reason)."""
        if not settings.outbound_calls_enabled:
            # The sole configured adapter is a local simulator. The flag stays
            # false to guarantee a future real adapter can never be reached.
            if isinstance(self.adapter, MockTelephonyAdapter):
                if self._is_opted_out(phone, awb):
                    return False, "customer_opted_out"
                if crud.has_recent_call(awb, within_minutes=60):
                    return False, "recent_call_exists"
                return True, "mock_only"
            return False, "outbound_calls_disabled"

        if not self._within_calling_hours():
            return False, "outside_calling_hours"

        if self._is_opted_out(phone, awb):
            return False, "customer_opted_out"

        if crud.has_recent_call(awb, within_minutes=60):
            return False, "recent_call_exists"

        if not self.adapter.is_available():
            return False, "telephony_unavailable"

        return True, "ok"

    def initiate_outbound_call(
        self,
        phone: str,
        awb: str,
        conversation_id: Optional[str] = None,
        language: str = "en",
    ) -> CallResult:
        """Attempt an outbound call. Returns the call result (mock or real).

        Raises nothing; failures are captured in CallResult.status == FAILED/BLOCKED.
        """
        call_id = str(uuid.uuid4())
        masked = self._mask_phone(phone)

        allowed, reason = self.should_call(phone, awb, conversation_id)
        if not allowed:
            crud.record_call_log(
                conversation_id=conversation_id,
                awb=awb,
                phone_masked=masked,
                call_status=CallStatus.BLOCKED,
                error=reason,
            )
            return CallResult(
                call_id=call_id,
                status=CallStatus.BLOCKED,
                phone_masked=masked,
                error=reason,
            )

        try:
            result = self.adapter.initiate_call(phone, awb, conversation_id)
        except Exception as exc:
            crud.record_call_log(
                conversation_id=conversation_id,
                awb=awb,
                phone_masked=masked,
                call_status=CallStatus.FAILED,
                error=str(exc),
            )
            return CallResult(
                call_id=call_id,
                status=CallStatus.FAILED,
                phone_masked=masked,
                error=str(exc),
            )

        # Persist the call log (mock-safe: only masked phone stored)
        crud.record_call_log(
            conversation_id=conversation_id,
            awb=awb,
            phone_masked=result.phone_masked or masked,
            call_status=result.status,
            duration_seconds=result.duration_seconds,
            transcript=result.transcript,
        )

        return result


outbound_calling_service = OutboundCallingService()
