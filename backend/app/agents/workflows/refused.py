"""Workflow D: CUSTOMER_REFUSED.

Objective: Understand whether the refusal was intentional.
If they insist they don't want the shipment -> confirm -> RTO -> close politely.
Never argue.
"""

from __future__ import annotations

from typing import Optional, Dict, Any

from .base import BaseWorkflow, WorkflowContext, WorkflowResult


class RefusedWorkflow(BaseWorkflow):
    reason_code = "CUSTOMER_REFUSED"

    _REPLIES = {
        "en": {
            "greeting": (
                "Hi! Our delivery partner reported that the order was refused. "
                "Could you let us know if you'd still like to receive it?"
            ),
            "confirm_rto": (
                "I understand you don't want this shipment. I'll mark it for "
                "return to origin. Is that correct?"
            ),
            "success": (
                "Thank you for letting us know. Your shipment has been marked "
                "for return. Have a good day."
            ),
            "failure": (
                "I'm sorry, I wasn't able to process the return just now. "
                "Our operations team will follow up with you."
            ),
            "opt_out": "Understood. We won't send you further delivery messages.",
            "abuse": (
                "I'm sorry you had a difficult experience. I'll share your case "
                "with our operations team, who can help you directly."
            ),
            "keep": (
                "Great, we'll arrange another delivery attempt. Please share a "
                "suitable date and slot (morning, afternoon, or evening)."
            ),
        },
        "hinglish": {
            "greeting": (
                "Hi! Hamare delivery partner ne report kiya hai ki order refuse "
                "kiya gaya tha. Kya aap abhi bhi ye receive karna chahenge?"
            ),
            "confirm_rto": (
                "Main samajhta hoon ki aap ye shipment nahi chahte. Main ise "
                "return to origin mark kar dunga. Kya ye sahi hai?"
            ),
            "success": (
                "Dhanyavad! Aapka shipment return ke liye mark kar diya gaya hai."
            ),
            "failure": (
                "Maaf kijiye, main abhi return process nahi kar paaya. Hamari operations team aapse sampark karegi."
            ),
            "opt_out": "Samajh gaya. Hum aapko aage delivery ke message nahi karenge.",
            "abuse": (
                "Maaf kijiye aapko kharab experience hua. Main aapka case operations team ke saath share karta hoon."
            ),
            "keep": ("Achha, hum dobara delivery arrange karenge. Kripya ek suitable date aur slot batayein."),
        },
        "hi": {
            "greeting": (
                "नमस्ते! हमारे डिलीवरी भागीदार ने सूचित किया है कि ऑर्डर अस्वीकार कर दिया गया था। "
                "क्या आप अभी भी इसे प्राप्त करना चाहेंगे?"
            ),
            "confirm_rto": (
                "मैं समझता हूं कि आप यह शिपमेंट नहीं चाहते। मैं इसे वापस मूल स्थान (रिटर्न टू ओरिजिन) चिह्नित करूंगा। क्या यह सही है?"
            ),
            "success": (
                "धन्यवाद! आपका शिपमेंट वापसी के लिए चिह्नित कर दिया गया है।"
            ),
            "failure": ("क्षमा करें, मैं अभी वापसी प्रक्रिया नहीं कर पाया। हमारा परिचालन दल आपसे संपर्क करेगा।"),
            "opt_out": "समझ गया। हम आपको डिलीवरी के और संदेश नहीं भेजेंगे।",
            "abuse": ("क्षमा करें आपको कठिन अनुभव हुआ। मैं आपका मामला हमारे परिचालन दल के साथ साझा करूंगा।"),
            "keep": ("ठीक है, हम फिर से डिलीवरी की व्यवस्था करेंगे। कृपया एक उपयुक्त तिथि और स्लॉट बताएं।"),
        },
        "ta": {
            'greeting': 'வணக்கம்! எங்கள் டெலிவரி கூட்டாளி ஆர்டர் நிராகரிக்கப்பட்டுள்ளது என்று தெரிவித்தார். நீங்கள் இன்னும் அதைப் பெற விரும்புகிறீர்களா?',
            'confirm_rto': 'நான் புரிந்துகொள்கிறேன், நீங்கள் இந்த ஷிப்மெண்டை விரும்பவில்லை. நான் அதை மீட்டெனம் கீழ் சுட்டிடுகிறேன்.それが சரியா?',
            'success': 'நன்றி! உங்கள் யூ gestationஆம் return க்கு mark செய்யப்பட்டது.',
            'failure': 'மன்னிக்கவும், நான் இப்போது return செயலாக்க முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.',
            'opt_out': 'எடுத்துக்கொள்ளFormat. மேலும் டெலிவரி message இல்லை.',
            'abuse': 'மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.',
            'keep': 'நன்றி, நாங்கள் மீண்டும் டெலிவரி ஏற்பாடு செய்வோம். தயவுசெய்து ஒரு matched நாள் மற்றும் ஸ்லாட்டை கூறுங்கள்.',
        },

    }

    def _t(self, key: str) -> str:
        return self._REPLIES.get(self.language, self._REPLIES["en"]).get(key, "")

    def _stage_greeting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        lowered = customer_text.lower().strip()
        if self._refusal(lowered) or self._negative(lowered):
            ctx.stage = "confirming"
            return WorkflowResult(reply=self._t("confirm_rto"), context=ctx)
        if self._positive(lowered):
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("keep"), context=ctx)
        return WorkflowResult(reply=self._t("greeting"), context=ctx)

    def _stage_confirming(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("confirm_rto"), context=ctx)
        lowered = customer_text.lower().strip()
        if self._positive(lowered) or self._confirm_yes(lowered):
            ctx.proposed_action = {"action": "rto"}
            ctx.confirmed_action = dict(ctx.proposed_action)
            ctx.stage = "executing"
            return WorkflowResult(
                reply="Processing return to origin now...",
                context=ctx,
                actions=[{"type": "rto", "payload": ctx.confirmed_action}],
            )
        if self._negative(lowered):
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("keep"), context=ctx)
        return WorkflowResult(reply=self._t("confirm_rto"), context=ctx)

    def _stage_executing(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if ctx.tms_write_status == "success":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("success"), context=ctx)
        if ctx.tms_write_status == "failed":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("failure"), context=ctx)
        return WorkflowResult(reply=self._t("confirm_rto"), context=ctx)

    @staticmethod
    def _positive(text: str) -> bool:
        return any(p in text.lower() for p in {"yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure", "please", "chahiye", "hai", "correct", "theek", "\u0939\u093e\u0901", "\u0939\u093e\u0902", "\u091c\u0940", "\u0920\u0940\u0915", "ஆம்", "சரி"})

    @staticmethod
    def _negative(text: str) -> bool:
        return any(p in text.lower() for p in {"no", "nahi", "nahin", "na", "don't", "do not", "cancel", "refuse", "mat", "chahiye nahi", "\u0928\u0939\u0940\u0902", "\u092e\u0924", "இல்லை"})

    @staticmethod
    def _refusal(text: str) -> bool:
        return any(k in text.lower() for k in {"never ordered", "cancel it", "waps", "\u0935\u093e\u092a\u0938", "\u0930\u0926\u094d\u0926", "वापस", "don't want", "do not want"})

    @staticmethod
    def _confirm_yes(text: str) -> bool:
        return any(k in text.lower() for k in {"yes", "correct", "sahi", "that's right", "that is correct"})
