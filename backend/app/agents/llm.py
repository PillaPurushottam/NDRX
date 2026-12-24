"""Provider-agnostic LLM interface for the NDR Rescue agent.

Keep business rules out of prompts. The LLM is used only for:
- language detection
- intent classification
- free-form field extraction

All validation, confirmation-before-action, date/slot rules, pincode
validation, and TMS execution are handled deterministically by the
workflow layer.

Supported providers (configurable via LLM_PROVIDER env var):
- stub: deterministic rule-based (no external API, reliable for eval)
- gnani: Gnani Evon LLM (OpenAI-compatible chat completions)
- openai: OpenAI chat completions
- azure: Azure OpenAI
- anthropic: Anthropic Messages
- gemini: Google Gemini

Customer PII (phone, full address) is never sent to an external model.
"""

from __future__ import annotations

import abc
import json
import re
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

import httpx

from ..config import settings
from ..security.pii import mask_customer_context, mask_customer_text


@dataclass
class LLMResult:
    language: str
    intent: str  # one of the workflow intents or a conversational meta-intent
    confidence: float
    entities: Dict[str, Any]
    raw: str = ""


class LLMProvider(abc.ABC):
    @abc.abstractmethod
    def analyze(self, text: str, context: Dict[str, Any]) -> LLMResult:
        """Analyze a customer message and return structured understanding."""
        raise NotImplementedError

    @abc.abstractmethod
    def generate_reply(
        self, context: Dict[str, Any], language: str
    ) -> str:
        """Generate the agent's next reply in the given language."""
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Script / language detection helpers (used by the stub provider)
# ---------------------------------------------------------------------------

_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_HINGLISH_HINTS = {
    "haan", "nahi", "nahin", "parso", "aaj", "kal", "kal subah", "shaam",
    "subah", "bhaiya", "thik", "sahi", "chahiye", "kya", "kaun", "jeeta",
    "match", "score", "phone", "batao", "galat", "theek", "bahut",
    "acchi", "achha", "nahi chahiye", "cancel", "online", "upi", "cash",
    "paisa", "rupee", "order", "delivery", "address", "pin", "pincode",
    "ghar", "flat", "house", "landmark", "mandir", "masjid",
}

_TAMIL_ABUSE = {"பயனற்ற", "தொல்லை", "ப zelf"}  # payanatra, thollai


def detect_language_stub(text: str) -> str:
    """Heuristic language detection for en / hinglish / hi / ta."""
    if not text or not text.strip():
        return "en"
    if _TAMIL_RE.search(text):
        return "ta"
    if _DEVANAGARI_RE.search(text):
        return "hi"
    lowered = text.lower()
    # Count Hinglish hints
    hint_hits = sum(1 for h in _HINGLISH_HINTS if h in lowered)
    latin_only = bool(re.fullmatch(r"[A-Za-z0-9\s\.,\?\!'\-]+", text.strip()))
    if hint_hits >= 1 and latin_only:
        return "hinglish"
    return "en"


# ---------------------------------------------------------------------------
# Stub provider (deterministic, no external API)
# ---------------------------------------------------------------------------

class StubProvider(LLMProvider):
    """Deterministic rule-based provider. Reliable, offline, PII-safe."""

    def __init__(self) -> None:
        self._slot_re = re.compile(
            r"\b(morning|afternoon|evening|subah|shaam|dupahar)\b", re.IGNORECASE
        )
        self._date_hints = {
            "today": 0, "aaj": 0, "tomorrow": 1, "kal": 1,
            "day after tomorrow": 2, "parso": 2, "onpar": 2,
        }

    def analyze(self, text: str, context: Dict[str, Any]) -> LLMResult:
        language = detect_language_stub(text)
        intent = self._classify_intent(text, context, language)
        entities = self._extract_entities(text, context, language, intent)
        confidence = 0.9 if intent != "unclear" else 0.4
        return LLMResult(
            language=language,
            intent=intent,
            confidence=confidence,
            entities=entities,
            raw=text,
        )

    def generate_reply(self, context: Dict[str, Any], language: str) -> str:
        # The workflow layer owns reply content; the stub just echoes a safe fallback.
        return ""

    # ---- internal helpers ---------------------------------------------------

    def _classify_intent(
        self, text: str, context: Dict[str, Any], language: str
    ) -> str:
        lowered = text.lower().strip()

        # STOP / opt-out takes priority
        from ..security.pii import is_stop_request, is_abusive

        if is_stop_request(text):
            return "opt_out"

        if is_abusive(text):
            return "abusive"

        if self._is_redirect(text):
            return "redirect"

        reason = (context or {}).get("reason_code", "")
        stage = (context or {}).get("workflow_stage", "greeting")

        # Greeting-stage responses
        if stage == "greeting":
            if reason == "CUSTOMER_NOT_REACHABLE":
                if self._is_positive(lowered):
                    return "collect_slot"
                if self._is_negative(lowered):
                    return "rto"
                return "unclear"
            if reason == "ADDRESS_ISSUE":
                # Any substantive address content -> collected
                if self._looks_like_address(text):
                    return "address_collected"
                return "unclear"
            if reason == "FUTURE_DELIVERY_REQUESTED":
                if self._is_positive(lowered):
                    return "collect_slot"
                if self._is_negative(lowered):
                    return "rto"
                return "unclear"
            if reason == "CUSTOMER_REFUSED":
                if self._is_negative(lowered) or self._refusal_keywords(lowered):
                    return "rto"
                if self._is_positive(lowered):
                    return "reattempt_confirm"
                return "unclear"
            if reason == "COD_NOT_READY":
                if self._prepaid_keywords(lowered):
                    return "prepaid"
                if self._is_positive(lowered):
                    return "reattempt_confirm"
                if self._is_negative(lowered):
                    return "rto"
                return "unclear"

        # Post-gathering stages
        if stage in ("collect_slot", "awaiting_confirmation", "confirming"):
            if self._is_positive(lowered):
                return "confirm"
            if self._is_negative(lowered):
                return "restart_slot"
            if self._extract_slot(text) or self._extract_date_offset(text) is not None:
                return "slot_provided"
            return "unclear"

        if stage == "address_collected":
            if self._is_positive(lowered):
                return "address_confirm"
            if self._is_negative(lowered):
                return "address_restart"
            return "unclear"

        if stage == "prepaid_offered":
            if self._prepaid_keywords(lowered) or self._is_positive(lowered):
                return "prepaid"
            if self._is_negative(lowered):
                return "reattempt_confirm"
            return "unclear"

        # Off-topic / redirect
        return "redirect"

    def _extract_entities(
        self, text: str, context: Dict[str, Any], language: str, intent: str
    ) -> Dict[str, Any]:
        entities: Dict[str, Any] = {}
        lowered = text.lower()

        slot = self._extract_slot(text)
        if slot:
            entities["slot"] = slot

        offset = self._extract_date_offset(text)
        if offset is not None:
            entities["day_offset"] = offset

        # Address components
        if intent in ("address_collected", "address_confirm", "address_update"):
            entities["line1"] = self._extract_line1(text)
            entities["landmark"] = self._extract_landmark(text)
            entities["pincode"] = self._extract_pincode(text)

        return entities

    # ----- extraction primitives -------------------------------------------

    def _is_positive(self, text: str) -> bool:
        positives = {
            "yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure",
            "please", "chahiye", "hai", "hai.", "theek", "correct",
            "aao", "aaja", "karo", "kar do", "bhej", "bhejo", "pay", "online",
            "हाँ", "हां", "जी", "ठीक", "சரி", "ஆம்", "வேண்டும்",
        }
        return any(p in text for p in positives)

    def _is_negative(self, text: str) -> bool:
        negatives = {
            "no", "nahi", "nahin", "na", "don't", "do not", "cancel",
            "refuse", "refusal", "mat", "bina", "chahiye nahi",
            "नहीं", "मत", "வேண்டாம்", "இல்லை",
        }
        return any(p in text for p in negatives)

    def _refusal_keywords(self, text: str) -> bool:
        return any(
            k in text for k in ("never ordered", "cancel it", "waps", "वापस", "रद्द")
        )

    def _prepaid_keywords(self, text: str) -> bool:
        return any(
            k in text
            for k in (
                "online", "upi", "prepaid", "link", "pay now", "pay karta",
                "sakta", "sakti", "payment", "cash nahi", "नकद नहीं",
                "पैसे नहीं", "डिजिटल भुगतान", "பணம் இல்லை", "ஆன்லைன்", "யுபிஐ",
                "पैसा नहीं", "आनलाइन", "ऑनलाइन",
            )
        )

    def _looks_like_address(self, text: str) -> bool:
        return bool(
            re.search(r"(flat|house|building|sector|nagar|road|street|pincode|pin|घर|मकान|सड़क|தெரு|வீடு|அஞ்சல் குறியீடு)", text, re.I)
        )

    @staticmethod
    def _is_redirect(text: str) -> bool:
        value = text.casefold().strip()
        phrases = ("cricket", "match", "weather", "tell me a joke", "movie", "song", "restaurant", "news", "politics", "instagram", "मैच कौन जीता", "आज मैच", "मौसम कैसा", "செய்தி என்ன", "வானிலை", "பாடல் சொல்லு")
        return any(phrase in value for phrase in phrases)

    def _extract_slot(self, text: str) -> Optional[str]:
        m = self._slot_re.search(text)
        if not m:
            return None
        slot = m.group(1).lower()
        mapping = {
            "morning": "morning", "subah": "morning",
            "afternoon": "afternoon", "dupahar": "afternoon",
            "evening": "evening", "shaam": "evening",
        }
        return mapping.get(slot)

    def _extract_date_offset(self, text: str) -> Optional[int]:
        lowered = text.lower()
        for hint, offset in self._date_hints.items():
            if hint in lowered:
                return offset
        # numeric "in 2 days", "2 din"
        m = re.search(r"(\d+)\s*(din|days|day)", lowered)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass
        return None

    def _extract_line1(self, text: str) -> Optional[str]:
        # Capture text up to landmark/pincode markers
        for marker in ("near", "ke paas", "pincode", "pin", "landmark"):
            idx = text.lower().find(marker)
            if idx != -1:
                segment = text[:idx].strip()
                if segment:
                    return segment
        return text.strip() if self._looks_like_address(text) else None

    def _extract_landmark(self, text: str) -> Optional[str]:
        lowered = text.lower()
        for marker in ("near", "ke paas", "landmark", "mandir", "temple", "atm"):
            idx = lowered.find(marker)
            if idx != -1:
                segment = text[idx + len(marker):].strip()
                # stop at pincode
                segment = re.split(r"\b(pincode|pin)\b", segment, flags=re.I)[0]
                segment = segment.strip(" ,.-")
                if segment:
                    return segment
        return None

    def _extract_pincode(self, text: str) -> Optional[str]:
        m = re.search(r"\b(\d{6})\b", text)
        return m.group(1) if m else None


# ---------------------------------------------------------------------------
# Gnani Evon LLM provider
# ---------------------------------------------------------------------------

# System prompt that keeps Evon within its role: understanding only.
# Business rules (validation, confirmation, date/slot, pincode, safety) live
# in the workflow layer; Evon is never allowed to execute TMS operations.
_EVON_SYSTEM_PROMPT = """You are an NDR (Non-Delivery Report) recovery assistant for Dellivery, a logistics company.

Your job is to UNDERSTAND the customer's message and return structured information:
1. The language they are using (en, hi, hinglish, ta)
2. Their intent relative to the delivery issue
3. Any entities they provide (date, slot, address, pincode, landmark, payment preference)

LANGUAGE DETECTION RULES (critical):
- en: English text in Latin script, e.g. "Hello", "I want delivery tomorrow morning"
- hi: Hindi in Devanagari script, e.g. "कल शाम को भेज दीजिए", "मुझे ऑर्डर नहीं चाहिए"
- hinglish: Hindi/English mixed in Roman (Latin) script, e.g. "Main ghar pe nahi tha", "Kal subah theek hai", "Cash nahi tha"
- ta: Tamil in Tamil script, e.g. "நாளை மாலை அனுப்புங்கள்", "பணம் இல்லை"

Detect the SCRIPT first:
- Devanagari characters (क, ख, ग, etc.) = hi
- Tamil characters (அ, ஆ, இ, etc.) = ta
- Latin script with Hindi words (subah, shaam, kal, parso, chahiye, etc.) = hinglish
- Latin script with only English words = en

IMPORTANT RULES:
- Never promise refunds, discounts, or free delivery.
- Never argue with the customer.
- Never schedule deliveries on Sundays.
- Never schedule more than 3 days ahead.
- Only valid slots: morning, afternoon, evening.
- If the customer says STOP or wants to opt out, flag it as opt_out.
- If the customer is abusive, flag it as abusive.
- Respond with valid JSON only.

Supported languages: en (English), hi (Hindi), hinglish (Hindi in Roman script), ta (Tamil).
"""


class GnaniEvonProvider(LLMProvider):
    """Gnani Evon LLM provider via OpenAI-compatible Chat Completions API.

    Uses httpx with connection pooling. Evon is used strictly
    for understanding (language detection, intent, entity extraction). All
    validation, confirmation-before-action, and TMS execution remain in the
    deterministic workflow layer.
    """

    def __init__(self) -> None:
        self.api_key = settings.gnani_api_key
        self.base_url = (settings.gnani_base_url or "https://api.vachana.ai").rstrip("/")
        self.model = settings.gnani_llm_model or "evon-v3.5"
        self.endpoint = f"{self.base_url}/v1/chat/completions"
        self._client = httpx.Client(timeout=httpx.Timeout(30.0))
        if not self.api_key:
            raise ValueError("GNANI_API_KEY is not configured")

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-API-Key-ID": self.api_key,
        }

    def analyze(self, text: str, context: Dict[str, Any]) -> LLMResult:
        """Analyze a customer message and return structured understanding via Evon."""
        reason_code = (context or {}).get("reason_code", "")
        stage = (context or {}).get("workflow_stage", "greeting")
        language = (context or {}).get("language", "en")

        # Build a masked, PII-safe context for the LLM
        safe_context = mask_customer_context(context or {})

        user_prompt = self._build_analysis_prompt(
            text=mask_customer_text(text),
            reason_code=reason_code,
            stage=stage,
            language=language,
            safe_context=safe_context,
        )

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": _EVON_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }

        try:
            resp = self._client.post(
                self.endpoint,
                headers=self._headers(),
                json=payload,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Evon API returned {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            parsed = self._parse_evon_json(content)
        except Exception as exc:
            # Keep workflows deterministic if Evon is unavailable.
            fallback = StubProvider().analyze(text, context)
            fallback.raw = f"evon_unavailable:{type(exc).__name__}"
            return fallback

        language = parsed.get("language", language or "en")
        intent = parsed.get("intent", "unclear")
        confidence = float(parsed.get("confidence", 0.7))
        entities = parsed.get("entities", {})

        return LLMResult(
            language=language,
            intent=intent,
            confidence=confidence,
            entities=entities,
            raw=content,
        )

    def generate_reply(self, context: Dict[str, Any], language: str) -> str:
        """Generate a natural agent reply via Evon in the customer's language."""
        reason_code = (context or {}).get("reason_code", "")
        stage = (context or {}).get("workflow_stage", "greeting")
        safe_context = mask_customer_context(context or {})
        collected = safe_context.get("collected_info", {})
        proposed = safe_context.get("proposed_action", {})

        user_prompt = (
            f"You are a polite Dellivery NDR recovery agent. "
            f"Reason: {reason_code}. Stage: {stage}. "
            f"Customer language: {language}. "
            f"Collected info: {json.dumps(collected, ensure_ascii=False)}. "
            f"Proposed action: {json.dumps(proposed, ensure_ascii=False)}. "
            f"Write a short, natural reply in {language} that matches the stage. "
            f"Do not promise refunds, discounts, or free delivery. "
            f"Do not ask for information already collected. "
            f"Return only the reply text, no JSON."
        )

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": _EVON_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.4,
        }

        try:
            resp = self._client.post(
                self.endpoint,
                headers=self._headers(),
                json=payload,
            )
            if resp.status_code != 200:
                return ""
            data = resp.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        except Exception:
            return ""

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _build_analysis_prompt(
        self,
        text: str,
        reason_code: str,
        stage: str,
        language: str,
        safe_context: Dict[str, Any],
    ) -> str:
        return (
            f"Customer message: {text}\n"
            f"NDR reason: {reason_code}\n"
            f"Conversation stage: {stage}\n"
            f"Current language: {language}\n"
            f"Context: {json.dumps(safe_context, ensure_ascii=False)}\n\n"
            "Return JSON with these fields:\n"
            "  language: one of 'en', 'hi', 'hinglish', 'ta'\n"
            "  intent: one of 'greeting', 'collect_slot', 'slot_provided', 'confirm', "
            "'address_collected', 'address_confirm', 'prepaid', 'opt_out', 'abusive', "
            "'rto', 'redirect', 'unclear', 'positive', 'negative'\n"
            "  confidence: 0.0 to 1.0\n"
            "  entities: object with any of slot, day_offset, line1, landmark, pincode\n"
            "Valid slots: morning, afternoon, evening. "
            "Valid dates: today to 3 days ahead, not Sunday. "
            "If the customer says STOP or wants no more messages, intent is 'opt_out'. "
            "If abusive, intent is 'abusive'."
        )

    @staticmethod
    def _parse_evon_json(content: str) -> Dict[str, Any]:
        try:
            return json.loads(content)
        except (json.JSONDecodeError, TypeError):
            # Try to extract JSON from within text
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(content[start : end + 1])
                except (json.JSONDecodeError, TypeError):
                    pass
            return {}


# ---------------------------------------------------------------------------
# Provider factory
# ---------------------------------------------------------------------------

_PROVIDERS: Dict[str, type] = {"stub": StubProvider, "gnani": GnaniEvonProvider}


def register_provider(name: str, cls: type) -> None:
    _PROVIDERS[name.lower()] = cls


def get_llm_provider() -> LLMProvider:
    name = settings.llm_provider or "stub"
    if name not in _PROVIDERS:
        raise ValueError(f"Unknown LLM provider: {name}")
    return _PROVIDERS[name]()
