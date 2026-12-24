"""Workflow B: ADDRESS_ISSUE.

Objective: Correct the delivery address.
Collect house/flat, street/building, landmark, pincode.
Validate pincode via TMS serviceability before writing.
"""

from __future__ import annotations

import re
from typing import Optional, Dict, Any, List

from .base import BaseWorkflow, WorkflowContext, WorkflowResult


class AddressIssueWorkflow(BaseWorkflow):
    reason_code = "ADDRESS_ISSUE"

    _REPLIES = {
        "en": {
            "greeting": (
                "Hi! We couldn't deliver your order because of an address issue. "
                "Could you please share your full delivery address: house/flat "
                "number, street/building, a nearby landmark, and pincode?"
            ),
            "collect_address": (
                "Thank you. Could you also share the pincode so we can confirm "
                "delivery is serviceable there?"
            ),
            "verifying": (
                "Let me verify that pincode with our delivery network."
            ),
            "invalid_pincode": (
                "Sorry, that pincode is not serviceable for delivery. Please "
                "share a valid, serviceable address and pincode."
            ),
            "confirm": (
                "I'll update your address to: {line1}, {landmark}, pincode "
                "{pincode}. Shall I go ahead?"
            ),
            "success": (
                "Thanks! Your address has been updated. We'll deliver your "
                "order to the corrected address."
            ),
            "failure": (
                "I'm sorry, I wasn't able to update the address just now. "
                "Our operations team will follow up with you."
            ),
            "opt_out": "Understood. We won't send you further delivery messages.",
            "abuse": (
                "I'm sorry you had a difficult experience. I'll share your case "
                "with our operations team, who can help you directly."
            ),
        },
        "hinglish": {
            "greeting": (
                "Hi! Hum aapka order deliver nahi kar paaye kyunki address mein "
                "problem thi. Kripya apna full delivery address batayein: "
                "house/flat number, street/building, ek paas ka landmark, aur pincode."
            ),
            "collect_address": (
                "Shukriya. Kripya pincode bhi batayein taaki hum confirm kar saken "
                "ki wahan delivery serviceable hai."
            ),
            "verifying": (
                "Main woh pincode check kar raha hoon delivery network mein."
            ),
            "invalid_pincode": (
                "Maaf kijiye, woh pincode delivery ke liye serviceable nahi hai. "
                "Kripya ek valid, serviceable address aur pincode batayein."
            ),
            "confirm": (
                "Main aapka address update kar dunga: {line1}, {landmark}, pincode "
                "{pincode}. Kya main aage badhun?"
            ),
            "success": (
                "Shukriya! Aapka address update kar diya gaya hai. Hum aapka order "
                "theek address par deliver karenge."
            ),
            "failure": (
                "Maaf kijiye, main abhi address update nahi kar paaya. Hamari "
                "operations team aapse sampark karegi."
            ),
            "opt_out": "Samajh gaya. Hum aapko aage delivery ke message nahi karenge.",
            "abuse": (
                "Maaf kijiye aapko kharab experience hua. Main aapka case "
                "operations team ke saath share karta hoon."
            ),
        },
        "hi": {
            "greeting": (
                "नमस्ते! हम आपके ऑर्डर की डिलीवरी पता समस्या के कारण नहीं कर पाए। "
                "कृपया अपना पूरा डिलीवरी पता बताएं: घर/फ्लैट नंबर, सड़क/भवन, "
                "एक पास का लैंडमार्क, और पिनकोड।"
            ),
            "collect_address": (
                "धन्यवाद। कृपया पिनकोड भी बताएं ताकि हम पुष्टि कर सकें कि "
                "वहां डिलीवरी सेवा योग्य है।"
            ),
            "verifying": (
                "मैं उस पिनकोड को हमारे डिलीवरी नेटवर्क से सत्यापित कर रहा हूं।"
            ),
            "invalid_pincode": (
                "क्षमा करें, वह पिनकोड डिलीवरी के लिए सेवा योग्य नहीं है। "
                "कृपया एक वैध, सेवा योग्य पता और पिनकोड बताएं।"
            ),
            "confirm": (
                "मैं आपके पते को {line1}, {landmark}, पिनकोड {pincode} पर अपडेट करूंगा। "
                "क्या मैं आगे बढ़ूं?"
            ),
            "success": (
                "धन्यवाद! आपका पता अपडेट कर दिया गया है। हम आपके ऑर्डर को "
                "सही पते पर डिलीवर करेंगे।"
            ),
            "failure": (
                "क्षमा करें, मैं अभी पता अपडेट नहीं कर पाया। हमारा परिचालन दल "
                "आपसे संपर्क करेगा।"
            ),
            "opt_out": "समझ गया। हम आपको डिलीवरी के और संदेश नहीं भेजेंगे।",
            "abuse": (
                "क्षमा करें आपको कठिन अनुभव हुआ। मैं आपका मामला हमारे परिचालन "
                "दल के साथ साझा करूंगा।"
            ),
        },
        "ta": {
            'greeting': 'வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை, ஏனெனில் முகவரியில் பிரச்சினை உள்ளது. தயவுசெய்து உங்கள் முழு டெலிவரி முகவரியை கூறுங்கள்: வீடு/ஃபிளேட் எண், தெரு/கட்டிடம், அருகில் உள்ள அடையாளம், மற்றும் பிளகococcus கேupatenரை.',
            'collect_address': 'நன்றி! தயவுசெய்து உங்கள் முழு டெலிவரி முகவரியை கூறுங்கள்: வீடு/ஃபிளேட் எண், தெரு/கட்டிடம், அருகில் உள்ள அடையாளம், மற்றும் பிளகococcus கே湾大门.',
            'verifying': 'நான் அந்த பிளகococcus கே湾大门郵便番号を சரிபார்க்கிறேன்.',
            'invalid_pincode': 'மன்னிக்கவும், அந்த பிளகococcus kohtara delivering வசதி இல்லை. தயவுசெய்து ஒரு valid serviceable முகவரி மற்றும் பிளகococcus கே灣大门ஐ கூறுங்கள்.',
            'confirm': 'நான் உங்கள் முகவரியை {line1}, {landmark}, பிளகococcus {pincode} க்குPath pointing across update செய்கிறேன்.進めてボタン?',
            'success': 'நன்றி! உங்கள் முகவரி புதுப்பிக்கப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை carries Philippine உங்களிடம் கொண்டு வருவோம்.',
            'failure': 'மன்னிக்கவும், நான் இப்போது முகவரியை update செய்ய முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.',
            'opt_out': 'எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.',
            'abuse': 'மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.',
        },

    }

    def _t(self, key: str) -> str:
        return self._REPLIES.get(self.language, self._REPLIES["en"]).get(key, "")

    # ------------------------------------------------------------------ #
    # Greeting
    # ------------------------------------------------------------------ #
    def _stage_greeting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        if self._looks_like_address(customer_text):
            ctx.collected = self._parse_address(customer_text)
            if ctx.collected.get("pincode"):
                ctx.stage = "validating"
                return WorkflowResult(
                    reply=self._t("verifying"),
                    context=ctx,
                    actions=[{"type": "validate_pincode", "payload": {"pincode": ctx.collected["pincode"]}}],
                )
            else:
                ctx.stage = "collecting"
                return WorkflowResult(reply=self._t("collect_address"), context=ctx)
        return WorkflowResult(reply=self._t("greeting"), context=ctx)

    # ------------------------------------------------------------------ #
    # Collecting
    # ------------------------------------------------------------------ #
    def _stage_collecting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("collect_address"), context=ctx)
        parsed = self._parse_address(customer_text)
        ctx.collected.update(parsed)
        if not ctx.collected.get("pincode"):
            return WorkflowResult(reply=self._t("collect_address"), context=ctx)
        ctx.stage = "validating"
        return WorkflowResult(
            reply=self._t("verifying"),
            context=ctx,
            actions=[{"type": "validate_pincode", "payload": {"pincode": ctx.collected["pincode"]}}],
        )

    # ------------------------------------------------------------------ #
    # Validating (pincode serviceability via TMS)
    # ------------------------------------------------------------------ #
    def _stage_validating(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        # Re-dispatch validation if we haven't got a result yet.
        if ctx.tms_write_status == "pending":
            return WorkflowResult(
                reply=self._t("verifying"),
                context=ctx,
                actions=[{"type": "validate_pincode", "payload": {"pincode": ctx.collected.get("pincode")}}],
            )
        if ctx.tms_write_status == "success":
            ctx.stage = "confirming"
            return WorkflowResult(reply=self._t("confirm").format(
                line1=ctx.collected.get("line1", ""),
                landmark=ctx.collected.get("landmark", ""),
                pincode=ctx.collected.get("pincode", ""),
            ), context=ctx)
        # failed -> ask for a new address
        ctx.collected = {}
        ctx.stage = "collecting"
        return WorkflowResult(reply=self._t("invalid_pincode"), context=ctx)

    # ------------------------------------------------------------------ #
    # Confirming
    # ------------------------------------------------------------------ #
    def _stage_confirming(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("confirm").format(
                line1=ctx.collected.get("line1", ""),
                landmark=ctx.collected.get("landmark", ""),
                pincode=ctx.collected.get("pincode", ""),
            ), context=ctx)
        lowered = customer_text.lower().strip()
        if self._positive(lowered):
            ctx.proposed_action = {
                "action": "address_update",
                "line1": ctx.collected.get("line1"),
                "landmark": ctx.collected.get("landmark"),
                "pincode": ctx.collected.get("pincode"),
            }
            ctx.confirmed_action = dict(ctx.proposed_action)
            ctx.stage = "executing"
            return WorkflowResult(
                reply="Confirming and updating address now...",
                context=ctx,
                actions=[{"type": "address_update", "payload": ctx.confirmed_action}],
            )
        if self._negative(lowered):
            ctx.collected = {}
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("collect_address"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            line1=ctx.collected.get("line1", ""),
            landmark=ctx.collected.get("landmark", ""),
            pincode=ctx.collected.get("pincode", ""),
        ), context=ctx)

    # ------------------------------------------------------------------ #
    # Executing
    # ------------------------------------------------------------------ #
    def _stage_executing(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if ctx.tms_write_status == "success":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("success"), context=ctx)
        if ctx.tms_write_status == "failed":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("failure"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            line1=ctx.collected.get("line1", ""),
            landmark=ctx.collected.get("landmark", ""),
            pincode=ctx.collected.get("pincode", ""),
        ), context=ctx)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _positive(text: str) -> bool:
        return any(p in text.lower() for p in {"yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure", "please", "chahiye", "hai", "correct", "theek", "\u0939\u093e\u0901", "\u0939\u093e\u0902", "\u091c\u0940", "\u0920\u0940\u0915", "ஆம்", "சரி"})

    @staticmethod
    def _negative(text: str) -> bool:
        return any(p in text.lower() for p in {"no", "nahi", "nahin", "na", "don't", "do not", "cancel", "refuse", "mat", "chahiye nahi", "\u0928\u0939\u0940\u0902", "\u092e\u0924", "இல்லை"})

    @staticmethod
    def _looks_like_address(text: str) -> bool:
        return bool(re.search(r"(flat|house|building|sector|nagar|road|street|pincode|pin|landmark|mandir|temple|atm|km)", text, re.I))

    @staticmethod
    def _parse_address(text: str) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        m = re.search(r"\b(\d{6})\b", text)
        if m:
            result["pincode"] = m.group(1)
        lowered = text.lower()
        for marker in ("near", "ke paas", "landmark", "mandir", "temple", "atm"):
            idx = lowered.find(marker)
            if idx != -1:
                segment = text[idx + len(marker):].strip()
                segment = re.split(r"\b(pincode|pin)\b", segment, flags=re.I)[0].strip(" ,.-")
                if segment:
                    result["landmark"] = segment
                break
        line1 = text
        for marker in ("near", "ke paas", "landmark", "pincode", "pin"):
            idx = lowered.find(marker)
            if idx != -1:
                line1 = text[:idx].strip()
                break
        line1 = re.sub(r"\b(pincode|pin)\b\s*\d*", "", line1, flags=re.I).strip(" ,.-")
        if line1:
            result["line1"] = line1
        return result
