"""Workflow A: CUSTOMER_NOT_REACHABLE.

Objective: Establish whether the customer still wants the shipment.
Collect a suitable date and time slot, confirm, then schedule re-attempt.
"""

from __future__ import annotations

from typing import Optional, Dict, Any, List

from .base import BaseWorkflow, WorkflowContext, WorkflowResult


class NotReachableWorkflow(BaseWorkflow):
    reason_code = "CUSTOMER_NOT_REACHABLE"

    _REPLIES = {
        "en": {
            "greeting": (
                "Hi! We tried delivering your order but couldn't reach you. "
                "Would you like us to arrange another delivery attempt?"
            ),
            "collect_slot": (
                "Great! Please share your preferred delivery date and slot "
                "(morning, afternoon, or evening)."
            ),
            "invalid_date": (
                "Sorry, I can only schedule deliveries from today up to 3 days "
                "ahead, and not on Sundays. Please share a valid date and slot."
            ),
            "confirm": (
                "I'll schedule your delivery for {date} in the {slot} slot. "
                "Shall I go ahead?"
            ),
            "success": (
                "Thanks! Your delivery has been rescheduled for {date} "
                "({slot} slot). We'll bring your order to you."
            ),
            "failure": (
                "I'm sorry, I wasn't able to reschedule the delivery just now. "
                "Our operations team will follow up with you shortly."
            ),
            "opt_out": "Understood. We won't send you further delivery messages.",
            "abuse": (
                "I'm sorry you had a difficult experience. I'll share your case "
                "with our operations team, who can help you directly."
            ),
        },
        "hinglish": {
            "greeting": (
                "Hi! Humein aapka order deliver karne ki koshish ki thi, lekin "
                "hum aap se sampark nahi kar paaye. Kya aap chahte hain ki hum "
                "dobara delivery arrange karein?"
            ),
            "collect_slot": (
                "Achha! Please apna preferred delivery date aur slot batayein "
                "(morning, afternoon, ya evening)."
            ),
            "invalid_date": (
                "Maaf kijiye, main sirf aaj se 3 din tak ki delivery schedule "
                "kar sakta hoon, aur Ravivar ko nahi. Kripya ek valid date aur "
                "slot batayein."
            ),
            "confirm": (
                "Main aapki delivery {date} ke liye {slot} slot mein schedule "
                "kar dunga. Kya main aage badhun?"
            ),
            "success": (
                "Shukriya! Aapki delivery {date} ({slot} slot) ke liye "
                "reschedule kar di gayi hai. Hum aapka order lekar aayenge."
            ),
            "failure": (
                "Maaf kijiye, main abhi delivery reschedule nahi kar paaya. "
                "Hamari operations team aapse jald hi sampark karegi."
            ),
            "opt_out": "Samajh gaya. Hum aapko aage delivery ke message nahi karenge.",
            "abuse": (
                "Maaf kijiye aapko kharab experience hua. Main aapka case "
                "operations team ke saath share karta hoon, jo aapki madad karegi."
            ),
        },
        "hi": {
            "greeting": (
                "नमस्ते! हमने आपके ऑर्डर की डिलीवरी करवाने की कोशिश की थी, "
                "लेकिन हम आपसे संपर्क नहीं कर पाए। क्या आप चाहते हैं कि हम "
                "फिर से डिलीवरी की व्यवस्था करें?"
            ),
            "collect_slot": (
                "ठीक है! कृपया अपनी पसंद की डिलीवरी तिथि और स्लॉट बताएं "
                "(सुबह, दोपहर, या शाम)।"
            ),
            "invalid_date": (
                "क्षमा करें, मैं केवल आज से 3 दिन तक की डिलीवरी शेड्यूल कर "
                "सकता हूं, और रविवार को नहीं। कृपया एक वैध तिथि और स्लॉट बताएं।"
            ),
            "confirm": (
                "मैं आपकी डिलीवरी {date} को {slot} स्लॉट में शेड्यूल कर दूंगा। "
                "क्या मैं आगे बढ़ूं?"
            ),
            "success": (
                "धन्यवाद! आपकी डिलीवरी {date} ({slot} स्लॉट) के लिए "
                "रीशेड्यूल कर दी गई है। हम आपका ऑर्डर लेकर आएंगे।"
            ),
            "failure": (
                "क्षमा करें, मैं अभी डिलीवरी रीशेड्यूल नहीं कर पाया। हमारा "
                "परिचालन दल जल्द ही आपसे संपर्क करेगा।"
            ),
            "opt_out": "समझ गया। हम आपको डिलीवरी के और संदेश नहीं भेजेंगे।",
            "abuse": (
                "क्षमा करें आपको कठिन अनुभव हुआ। मैं आपका मामला हमारे "
                "परिचालन दल के साथ साझा करूंगा, जो आपकी सीधे सहायता करेगा।"
            ),
        },
        "ta": {
            'greeting': 'வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முயன்றோம், ஆனால் உங்களை தொடர்பு கொள்ள முடியவில்லை. மீண்டும் டெலிவரி ஏற்பாடு செய்ய வேண்டுமா?',
            'collect_slot': 'நன்றி! தயவுசெய்து உங்களுக்குப் பிடிக்கும் டெலிவரி நாள் மற்றும் ஸ்லாட்டை கூறுங்கள் (காலை, மதியம், அல்லது மாலை).',
            'invalid_date': 'மன்னிக்கவும், இன்று முதல் 3 நாடுகள் வரை மட்டுமே டெலிவரி திட்டமிட முடியும், ஞாயிற்றுக்கிழமை அல்ல. தயவுசெய்து ஒரு சரியான நாள் மற்றும் ஸ்லாட்டை கூறுங்கள்.',
            'confirm': 'நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் திட்டமிடுகிறேன். முன்னேறுகிறேனா?',
            'success': 'நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்கு திட்டமிடப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை கொண்டு வருவோம்.',
            'failure': 'மன்னிக்கவும், நான் இப்போது டெலிவரியை திட்டமிட முடியவில்லை. எங்கள் செயல்பாடுகள் குழு விரைவில் உங்களைத் தொடர்பு கொள்வார்கள்.',
            'opt_out': 'எடுத்துக்கொள்ளோம். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.',
            'abuse': 'மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் குழுவுடன் பகிரப்பட்டுள்ளது, அவர்கள் உங்களுக்கு உதவுவார்கள்.',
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
        lowered = customer_text.lower().strip()
        # Single-turn: customer already gave date + slot
        offset, slot = self.extract_date_and_slot(customer_text)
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
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("collect_slot"), context=ctx)
        if self._negative(lowered) or self._refusal(lowered):
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("opt_out"), context=ctx, close=False)
        return WorkflowResult(reply=self._t("greeting"), context=ctx)

    # ------------------------------------------------------------------ #
    # Collecting slot
    # ------------------------------------------------------------------ #
    def _stage_collecting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("collect_slot"), context=ctx)
        offset = self._extract_offset(customer_text)
        slot = self._extract_slot(customer_text)
        ctx.collected["date_offset"] = offset
        ctx.collected["slot"] = slot

        if offset is None or slot is None:
            return WorkflowResult(
                reply=self._t("collect_slot"),
                context=ctx,
            )
        valid_offset = self.validate_date_offset(offset)
        valid_slot = self.validate_slot(slot)
        if valid_offset is None or valid_slot is None:
            ctx.collected = {}
            return WorkflowResult(reply=self._t("invalid_date"), context=ctx)
        ctx.collected["date_offset"] = valid_offset
        ctx.collected["slot"] = valid_slot
        ctx.collected["date"] = self.target_date(valid_offset)
        ctx.stage = "confirming"
        return WorkflowResult(
            reply=self._t("confirm").format(
                date=ctx.collected["date"], slot=ctx.collected["slot"]
            ),
            context=ctx,
        )

    # ------------------------------------------------------------------ #
    # Confirming
    # ------------------------------------------------------------------ #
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
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("collect_slot"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    # ------------------------------------------------------------------ #
    # Executing
    # ------------------------------------------------------------------ #
    def _stage_executing(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if ctx.tms_write_status == "success":
            ctx.stage = "completed"
            return WorkflowResult(
                reply=self._t("success").format(
                    date=ctx.collected["date"], slot=ctx.collected["slot"]
                ),
                context=ctx,
            )
        if ctx.tms_write_status == "failed":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("failure"), context=ctx)
        return WorkflowResult(reply=self._t("confirm").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _positive(text: str) -> bool:
        return any(p in text for p in {"yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure", "please", "chahiye", "hai", "correct", "theek", "\u0939\u093e\u0901", "\u0939\u093e\u0902", "\u091c\u0940", "\u0920\u0940\u0915", "ஹா", "ஆம்"})

    @staticmethod
    def _negative(text: str) -> bool:
        return any(p in text for p in {"no", "nahi", "nahin", "na", "don't", "do not", "cancel", "refuse", "mat", "chahiye nahi", "\u0928\u0939\u0940\u0902", "\u092e\u0924", "இல்லை"})

    @staticmethod
    def _refusal(text: str) -> bool:
        return any(k in text for k in {"never ordered", "cancel it", "waps", "\u0935\u093e\u092a\u0938", "\u0930\u0926\u094d\u0926", "वापस", "ரத்து"})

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
