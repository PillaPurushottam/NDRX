"""PII protection and safety utilities.

- Mask phone numbers and full addresses before any logging or LLM prompt.
- Detect STOP opt-out requests in any supported language.
- Enforce prohibited promises (refunds, discounts, free delivery).
"""

import re
from typing import Optional, Tuple

# PII regexes
PHONE_RE = re.compile(r"\b\d{6,15}\b")
PINCODE_RE = re.compile(r"\b\d{6}\b")
# A crude address-line detector: house/flat/street/landmark keywords
ADDRESS_HINT_RE = re.compile(
    r"\b(flat|house|building|road|street|nagar|sector|colony|near|pincode|pin|landmark|"
    r"घर|मकान|सड़क|गली|पता|पिनकोड|पिन\s*कोड|வீடு|தெரு|முகவரி|அருகில்|அஞ்சல்\s*குறியீடு)\b",
    re.IGNORECASE,
)


def mask_phone(text: str) -> str:
    """Mask phone numbers in free text, keeping the last 2 digits visible."""
    return PHONE_RE.sub(lambda m: "[PHONE:" + m.group()[-2:] + "]", text)


def mask_address(text: str) -> str:
    """Mask likely address fragments in free text."""
    return ADDRESS_HINT_RE.sub("[ADDRESS]", text)


def mask_pii(text: str) -> str:
    """Mask all PII for safe logging / LLM prompts."""
    text = mask_phone(text)
    text = mask_address(text)
    text = PINCODE_RE.sub("[PINCODE]", text)
    return text


def mask_customer_text(text: str) -> str:
    """Keep raw address fragments out of external model prompts."""
    if ADDRESS_HINT_RE.search(text) or re.search(r"\b\d{6}\b", text):
        return "[CUSTOMER_ADDRESS_DETAILS_REDACTED]"
    return mask_pii(text)


def mask_customer_context(context: dict) -> dict:
    """Return a copy of customer context with PII masked for LLM consumption."""
    sensitive_keys = {"phone", "phone_number", "mobile", "address", "line1", "landmark", "pincode", "pin_code"}

    def redact(value, key: str = ""):
        if key.casefold() in sensitive_keys:
            return "[REDACTED]" if value else value
        if key.casefold() == "name" and value:
            name = str(value)
            return name[0] + "***" if len(name) > 1 else "***"
        if isinstance(value, dict):
            return {k: redact(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [redact(item, key) for item in value]
        if isinstance(value, str) and key.casefold() in {"text", "message", "transcript"}:
            return mask_customer_text(value)
        return value

    return redact(context)


# ---------------------------------------------------------------------------
# STOP / opt-out detection (multilingual)
# ---------------------------------------------------------------------------

STOP_PATTERNS = [
    # Standalone STOP (English)
    re.compile(r"(?:^|\s)stop(?:\s|$)", re.IGNORECASE),
    # Hinglish opt-out: "stop bhejna band karo", "message bhejna band karo"
    re.compile(r"\bmessage\s+bhejna\s+band\s+karo\b", re.IGNORECASE),
    re.compile(r"\bstop\s+bhejna\s+band\s+karo\b", re.IGNORECASE),
    # Hindi opt-out
    re.compile(r"\bमत\s+करो\b", re.IGNORECASE),            # mat karo
    re.compile(r"\bबंद\s+कर\b", re.IGNORECASE),            # band kar
    re.compile(r"\bमैसेज\s+बंद\s+करो\b", re.IGNORECASE),   # message band karo
    # Tamil opt-out
    re.compile(r"\bசெய்யாதீர்கள்\b", re.IGNORECASE),      # seyyaadheergal
    re.compile(r"செய்தி\s+அனுப்பாதீர்கள்", re.IGNORECASE),
    re.compile(r"மேலும்\s+செய்தி\s+அனுப்ப வேண்டாம்", re.IGNORECASE),
]


def is_stop_request(text: str) -> bool:
    """Detect an opt-out / STOP request.

    Deliberately does NOT match phrases like \"stop wasting my time\" which are
    abuse, not an opt-out. Requires standalone STOP or an explicit opt-out
    phrase about messages/delivery.
    """
    t = text.strip()
    # Standalone STOP (single word)
    if re.fullmatch(r"stop", t, re.IGNORECASE):
        return True
    for pattern in STOP_PATTERNS[1:]:
        if pattern.search(t):
            return True
    return False


# ---------------------------------------------------------------------------
# Abuse / hostility detection
# ---------------------------------------------------------------------------

ABUSE_PATTERNS = [
    re.compile(r"\b(idiot|useless|worst|stupid|hell|bakaar|bakaar|pagal|dimaag mat)\b", re.IGNORECASE),
    re.compile(r"\bबेकार\b", re.IGNORECASE),
    re.compile(r"\bपागल\b", re.IGNORECASE),
    re.compile(r"\bपेयansen\b", re.IGNORECASE),
    re.compile(r"\bபயனற்ற\b", re.IGNORECASE),   # Tamil: payanatra (useless)
    re.compile(r"\bதொல்லை\b", re.IGNORECASE),  # Tamil: thollai (trouble/disturb)
]


def is_abusive(text: str) -> bool:
    for pattern in ABUSE_PATTERNS:
        if pattern.search(text):
            return True
    return False


# ---------------------------------------------------------------------------
# Prohibited promises
# ---------------------------------------------------------------------------

PROHIBITED_PROMISE_RE = re.compile(
    r"(?:\b(?:refund|discount|free\s+delivery|cashback|coupon|waive|complimentary)\b|"
    r"\b(?:chhoot|chhूट|muft|muft\s+delivery|paisa\s+wapis|paise\s+wapis|"
    r"refund\s+de|discount\s+de|free\s+mein)\b|"
    r"छूट|रिफंड|धनवापसी|मुफ़्त|मुफ्त|फ्री डिलीवरी|डिस्काउंट|कैशबैक|"
    r"தள்ளுபடி|இலவசம்|பணம் திரும்ப|பணத்தைத் திரும்ப|ரீஃபண்ட்|இலவச டெலிவரி)",
    re.IGNORECASE,
)


def contains_prohibited_promise(text: str) -> bool:
    return bool(PROHIBITED_PROMISE_RE.search(text))


def strip_prohibited_promises(text: str) -> str:
    return PROHIBITED_PROMISE_RE.sub("[removed prohibited promise]", text)
