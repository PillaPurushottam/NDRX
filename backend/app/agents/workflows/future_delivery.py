"""Workflow C: FUTURE_DELIVERY_REQUESTED.

Objective: Schedule delivery according to customer preference.
Collect preferred date and slot.
Allowed slots: morning, afternoon, evening.
Allowed dates: today up to 3 days ahead. Sundays not allowed.
"""

from __future__ import annotations

from typing import Optional, Dict, Any

from .base import BaseWorkflow, WorkflowContext, WorkflowResult


class FutureDeliveryWorkflow(BaseWorkflow):
    reason_code = "FUTURE_DELIVERY_REQUESTED"

    _REPLIES = {
        "en": {
            "greeting": (
                "Hi! We understand you requested delivery later. Which date "
                "would work for you? We can schedule today up to 3 days ahead, "
                "not on Sundays. Please also pick a slot: morning, afternoon, "
                "or evening."
            ),
            "invalid_date": (
                "Sorry, that date isn't allowed. Please choose a date from "
                "today up to 3 days ahead (not Sunday) and a slot: morning, "
                "afternoon, or evening."
            ),
            "confirm": (
                "I'll schedule your delivery for {date} in the {slot} slot. "
                "Shall I go ahead?"
            ),
            "success": (
                "Thanks! Your delivery is scheduled for {date} ({slot} slot). "
                "We'll bring your order to you."
            ),
            "failure": (
                "I'm sorry, I wasn't able to schedule the delivery just now. "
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
                "Hi! Hum samajhte hain ki aapne delivery ke liye baad ki "
                "taariq mangi thi. Kaunsa date aapke liye theek hai? Hum aaj "
                "se 3 din tak schedule kar sakte hain, Ravivar nahi. Kripya ek "
                "slot bhi chunein: morning, afternoon, ya evening."
            ),
            "invalid_date": (
                "Maaf kijiye, woh date allowed nahi hai. Kripya aaj se 3 din tak "
                "ki date (Ravivar nahi) aur slot chunein: morning, afternoon, "
                "ya evening."
            ),
            "confirm": (
                "Main aapki delivery {date} ke liye {slot} slot mein schedule "
                "kar dunga. Kya main aage badhun?"
            ),
            "success": (
                "Shukriya! Aapki delivery {date} ({slot} slot) ke liye schedule "
                "kar di gayi hai."
            ),
            "failure": (
                "Maaf kijiye, main abhi delivery schedule nahi kar paaya. Hamari "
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
                "नमस्ते! हम समझते हैं कि आपने बाद में डिलीवरी की तारीख मांगी थी। "
                "आपके लिए कौन सी तारीख ठीक है? हम आज से 3 दिन तक की डिलीवरी "
                "शेड्यूल कर सकते हैं, रविवार को नहीं। कृपया एक स्लॉट भी चुनें: "
                "सुबह, दोपहर, या शाम।"
            ),
            "invalid_date": (
                "क्षमा करें, वह तारीख अनुमेय नहीं है। कृपया आज से 3 दिन तक की "
                "तारीख (रविवार नहीं) और एक स्लॉट चुनें: सुबह, दोपहर, या शाम।"
            ),
            "confirm": (
                "मैं आपकी डिलीवरी {date} को {slot} स्लॉट में शेड्यूल कर दूंगा। "
                "क्या मैं आगे बढ़ूं?"
            ),
            "success": (
                "धन्यवाद! आपकी डिलीवरी {date} ({slot} स्लॉट) के लिए शेड्यूल "
                "कर दी गई है। हम आपका ऑर्डर लेकर आएंगे।"
            ),
            "failure": (
                "क्षमा करें, मैं अभी डिलीवरी शेड्यूल नहीं कर पाया। हमारा परिचालन दल "
                "आपसे संपर्क करेगा।"
            ),
            "opt_out": "समझ गया। हम आपको डिलीवरी के और संदेश नहीं भेजेंगे।",
            "abuse": (
                "क्षमा करें आपको कठिन अनुभव हुआ। मैं आपका मामला हमारे परिचालन "
                "दल के साथ साझा करूंगा।"
            ),
        },
        "ta": {
            'greeting': 'வணக்கம்! நீங்கள் டெலிவரிக்கு பின்னர் கேட்டது என்பதை நாங்கள் புரிந்துகொள்கிறோம். எந்த நாள் உங்களுக்கு நல்லது? நாங்கள் இன்று முதல் 3 நாடுகள் வரை திட்டமிட முடியும், ஞாயிற்றுக்கிழமை அல்ல. தயவுசெய்து ஒரு ஸ்லாட்டை தேர்ந்தெடுங்கள்: காலை, மதியம், அல்லது மாலை.',
            'invalid_date': 'மன்னிக்கவும், அந்த நாள் அனுமதி இல்லை. தயவுசெய்து இன்று முதல் 3 நாடுகள் வரை (ஞாயிறு எப்பிலும் இல்லை) ஒரு நாள் மற்றும் ஸ்லாட்டை தேர்ந்தெடுங்கள்: காலை, மதியம், மாலை.',
            'confirm': 'நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் திட்டமிடுகிறேன்.進めてボタン?',
            'success': 'நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்கு திட்டமிடப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை carries Philippine உங்களிடம் கொண்டு வருவோம்.',
            'failure': 'மன்னிக்கவும், நான் இப்போது டெலிவரியை திட்டமிட முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.',
            'opt_out': 'எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.',
            'abuse': 'மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.',
        },

    }

    def _t(self, key: str) -> str:
        return self._REPLIES.get(self.language, self._REPLIES["en"]).get(key, "")

    def _stage_greeting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        offset, slot = self.extract_date_and_slot(customer_text)
        lowered = customer_text.lower().strip()
        if self._positive(lowered) or (offset is not None and slot is not None):
            if offset is not None and slot is not None:
                valid_offset = self.validate_date_offset(offset)
                valid_slot = self.validate_slot(slot)
                if valid_offset is not None and valid_slot is not None:
                    ctx.collected = {
                        "date_offset": valid_offset,
                        "slot": valid_slot,
                        "date": self.target_date(valid_offset),
                    }
                    ctx.stage = "confirming"
                    return WorkflowResult(
                        reply=self._t("confirm").format(
                            date=ctx.collected["date"], slot=ctx.collected["slot"]
                        ),
                        context=ctx,
                    )
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        if self._negative(lowered):
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("opt_out"), context=ctx, close=False)
        return WorkflowResult(reply=self._t("greeting"), context=ctx)

    def _stage_confirming(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("confirm").format(
                date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
            ), context=ctx)
        lowered = customer_text.lower().strip()
        if self._positive(lowered):
            ctx.proposed_action = {
                "action": "reattempt",
                "date": ctx.collected["date"],
                "slot": ctx.collected["slot"],
            }
            ctx.confirmed_action = dict(ctx.proposed_action)
            ctx.stage = "executing"
            return WorkflowResult(
                reply="Confirming and scheduling now...",
                context=ctx,
                actions=[{"type": "reattempt", "payload": ctx.confirmed_action}],
            )
        if self._negative(lowered):
            ctx.collected = {}
            ctx.stage = "greeting"
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    def _stage_executing(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if ctx.tms_write_status == "success":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("success").format(
                date=ctx.collected["date"], slot=ctx.collected["slot"]
            ), context=ctx)
        if ctx.tms_write_status == "failed":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("failure"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    # ---- helpers --------------------------------------------------------
    @staticmethod
    def _positive(text: str) -> bool:
        return any(p in text.lower() for p in {"yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure", "please", "chahiye", "hai", "correct", "theek", "\u0939\u093e\u0901", "\u0939\u093e\u0902", "\u091c\u0940", "\u0920\u0940\u0915", "ஆம்", "சரி"})

    @staticmethod
    def _negative(text: str) -> bool:
        return any(p in text.lower() for p in {"no", "nahi", "nahin", "na", "don't", "do not", "cancel", "refuse", "mat", "chahiye nahi", "\u0928\u0939\u0940\u0902", "\u092e\u0924", "இல்லை"})

    @staticmethod
    def _extract_slot(text: str) -> Optional[str]:
        lowered = text.casefold()
        if any(word in lowered for word in ("morning", "subah", "सुबह", "காலை")): return "morning"
        if any(word in lowered for word in ("afternoon", "dupahar", "दोपहर", "மதியம்")): return "afternoon"
        if any(word in lowered for word in ("evening", "shaam", "शाम", "மாலை")): return "evening"
        return None

    @staticmethod
    def _extract_offset(text: str) -> Optional[int]:
        import re
        lowered = text.casefold()
        if any(word in lowered for word in ("day after tomorrow", "parso", "परसों", "நாளை மறுநாள")): return 2
        if any(word in lowered for word in ("today", "aaj", "आज", "இன்று")): return 0
        if any(word in lowered for word in ("tomorrow", "kal", "कल", "நாளை")): return 1
        match = re.search(r"(\d+)\s*(din|days|day)", lowered)
        return int(match.group(1)) if match else None
