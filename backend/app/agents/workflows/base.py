"""Base class for NDR conversation workflows.

Each workflow is an explicit state machine. The LLM provides language
detection + intent/entities; the workflow owns validation, confirmation,
and structured outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Tuple
from datetime import date, timedelta
import re

from ...security.pii import is_stop_request, is_abusive


@dataclass
class WorkflowContext:
    reason_code: str
    language: str = "en"
    stage: str = "greeting"  # greeting | collecting | validating | confirming | executing | completed | escalated | opted_out
    collected: Dict[str, Any] = field(default_factory=dict)
    proposed_action: Optional[Dict[str, Any]] = None
    confirmed_action: Optional[Dict[str, Any]] = None
    tms_write_status: str = "pending"  # pending | success | failed | not_required
    reminder_sent: bool = False
    human_takeover: bool = False
    messages: List[Dict[str, str]] = field(default_factory=list)
    brand_tone: str = "polite"
    brand_permitted_actions: Optional[List[str]] = None


@dataclass
class WorkflowResult:
    reply: str
    actions: List[Dict[str, Any]] = field(default_factory=list)  # TMS actions to execute
    context: WorkflowContext = field(default_factory=WorkflowContext)
    escalate: bool = False
    close: bool = False  # close conversation politely (abuse/refusal without write)


class BaseWorkflow:
    reason_code: str = "BASE"
    # Allowed future delivery window (days ahead from today, IST)
    max_days_ahead: int = 3
    allowed_slots: Tuple[str, ...] = ("morning", "afternoon", "evening")
    sunday_allowed: bool = False

    def __init__(self, language: str = "en") -> None:
        self.language = language

    # ------------------------------------------------------------------ #
    # Entry point
    # ------------------------------------------------------------------ #
    def handle(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        # Safety: STOP opt-out always wins
        if customer_text and self._is_stop(customer_text):
            ctx.stage = "opted_out"
            return WorkflowResult(
                reply=self._opt_out_reply(ctx.language),
                context=ctx,
                close=False,
            )

        # Safety: abuse / hostility -> close politely, no write-back
        if customer_text and self._is_abusive(customer_text):
            ctx.stage = "completed"
            return WorkflowResult(
                reply=self._abuse_reply(ctx.language),
                context=ctx,
                close=True,
            )

        # Human takeover blocks automation
        if ctx.human_takeover:
            return WorkflowResult(
                reply=self._human_takeover_reply(ctx.language),
                context=ctx,
            )

        # Route by stage
        handler = getattr(self, f"_stage_{ctx.stage}", self._stage_greeting)
        return handler(customer_text, ctx)

    # ------------------------------------------------------------------ #
    # Stage handlers (subclasses override)
    # ------------------------------------------------------------------ #
    def _stage_greeting(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._greeting_reply(ctx.language), context=ctx)
        # Redirect intent: steer off-topic messages back to delivery
        lowered = customer_text.lower().strip()
        delivery_keywords = [
            "deliver", "delivery", "order", "order", "shipment", "shipment",
            "address", "address", "slot", "slot", "date", "date", "time", "time",
            "cash", "cash", "prepaid", "prepaid", "online", "online",
            "upi", "upi", "payment", "payment", "cash", "cash",
            "ready", "ready", "ready", "ready", "ready", "ready",
            "morning", "morning", "afternoon", "afternoon", "evening", "evening",
            "today", "today", "tomorrow", "tomorrow", "parso", "parso",
            "yes", "yes", "no", "no", "haan", "haan", "nahi", "nahi",
            "ok", "ok", "okay", "okay", "sure", "sure", "please", "please",
            "chahiye", "chahiye", "hai", "hai", "theek", "theek",
            "सुबह", "सुबह", "दोपहर", "दोपहर", "शाम", "शाम",
            "आज", "आज", "कल", "कल", "परसों", "परसों",
        ]
        has_delivery_keyword = any(k in lowered for k in delivery_keywords)
        if not has_delivery_keywords and not self._positive(lowered) and not self._negative(lowered):
            # Off-topic message - redirect back to delivery
            return WorkflowResult(
                reply=self._t("redirect"),
                context=ctx,
                outcome=None,
            )
        return WorkflowResult(
            reply=self._greeting_reply(ctx.language),
            context=ctx,
        )

    def _stage_collecting(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        return WorkflowResult(
            reply=self._collecting_reply(ctx.language, ctx),
            context=ctx,
        )

    def _stage_validating(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        return WorkflowResult(
            reply=self._validating_reply(ctx.language, ctx),
            context=ctx,
        )

    def _stage_confirming(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        return WorkflowResult(
            reply=self._confirming_reply(ctx.language, ctx),
            context=ctx,
        )

    def _stage_executing(
        self, customer_text: Optional[str], ctx: WorkflowContext
    ) -> WorkflowResult:
        return WorkflowResult(
            reply=self._executing_reply(ctx.language, ctx),
            context=ctx,
        )

    # ------------------------------------------------------------------ #
    # Reply content (subclasses must provide localized strings)
    # ------------------------------------------------------------------ #
    def _greeting_reply(self, language: str) -> str:
        return "Hello! Could you please help us with your delivery?"

    def _collecting_reply(self, language: str, ctx: WorkflowContext) -> str:
        return "Please share the needed details."

    def _validating_reply(self, language: str, ctx: WorkflowContext) -> str:
        return "Let me verify those details."

    def _confirming_reply(self, language: str, ctx: WorkflowContext) -> str:
        return "Shall I go ahead with this?"

    def _executing_reply(self, language: str, ctx: WorkflowContext) -> str:
        return "Done. I have updated your delivery."

    def _opt_out_reply(self, language: str) -> str:
        return "Understood. We won't message you again about this delivery."

    def _abuse_reply(self, language: str) -> str:
        return (
            "I'm sorry you had a difficult experience. I'll end this "
            "automated conversation and share your case with our operations "
            "team, who can help you directly."
        )

    def _human_takeover_reply(self, language: str) -> str:
        return "An operations agent is now handling your conversation."

    # ------------------------------------------------------------------ #
    # Safety helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _is_stop(text: str) -> bool:
        return is_stop_request(text)

    @staticmethod
    def _is_abusive(text: str) -> bool:
        return is_abusive(text)

    # ------------------------------------------------------------------ #
    # Deterministic validation helpers
    # ------------------------------------------------------------------ #
    @classmethod
    def validate_slot(cls, slot: Optional[str]) -> Optional[str]:
        if slot is None:
            return None
        return slot if slot in cls.allowed_slots else None

    @classmethod
    def validate_date_offset(cls, offset: Optional[int]) -> Optional[int]:
        if offset is None:
            return None
        if offset < 0 or offset > cls.max_days_ahead:
            return None
        target = date.today() + timedelta(days=offset)
        if not cls.sunday_allowed and target.weekday() == 6:  # Sunday
            return None
        return offset

    @classmethod
    def target_date(cls, offset: int) -> str:
        return (date.today() + timedelta(days=offset)).isoformat()

    # ------------------------------------------------------------------
    # Combined date + slot extraction (for single-turn resolutions)
    # ------------------------------------------------------------------
    _SLOT_RE = re.compile(
        r"\b(morning|afternoon|evening|subah|shaam|dupahar|सुबह|शाम|दोपहर|காலை|மதியம்|மாலை)\b",
        re.IGNORECASE,
    )
    _DATE_HINTS = {
        # English / Hinglish
        "today": 0, "aaj": 0, "tomorrow": 1, "kal": 1,
        "day after tomorrow": 2, "parso": 2, "onpar": 2,
        # Hindi
        "आज": 0, "कल": 1, "परसों": 2, "परसों शाम": 2, "परसों सुबह": 2,
        "कल शाम": 1, "कल सुबह": 1, "कल दोपहर": 1,
        # Tamil
        "இன்று": 0, "நாளை மறுநாள்": 2, "நாளை": 1,
    }

    @classmethod
    def extract_date_and_slot(cls, text: str) -> Tuple[Optional[int], Optional[str]]:
        lowered = text.lower()
        offset = None
        # Check multi-word hints first (longest first)
        for hint, off in sorted(cls._DATE_HINTS.items(), key=lambda x: -len(x[0])):
            if hint in lowered:
                offset = off
                break
        if offset is None:
            m = re.search(r"(\d+)\s*(din|days|day|दिन|நாட்கள்|நாள்)", lowered)
            if m:
                try:
                    offset = int(m.group(1))
                except ValueError:
                    pass
        slot = None
        m = cls._SLOT_RE.search(text)
        if m:
            mapping = {
                "morning": "morning", "subah": "morning", "सुबह": "morning",
                "afternoon": "afternoon", "dupahar": "afternoon", "दोपहर": "afternoon",
                "evening": "evening", "shaam": "evening", "शाम": "evening",
                "காலை": "morning", "மதியம்": "afternoon", "மாலை": "evening",
            }
            slot = mapping.get(m.group(1))
        return offset, slot
