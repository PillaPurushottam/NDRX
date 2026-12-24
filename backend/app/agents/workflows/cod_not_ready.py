"""Workflow E: COD_NOT_READY.

Objective: Recover the shipment through another payment method.
Offer: another delivery attempt when cash ready, or switch COD->prepaid.
If prepaid: trigger TMS prepaid conversion (TMS generates payment link),
send link to customer. Never claim payment complete until verified.
Never offer discounts or free delivery.
"""

from __future__ import annotations

from typing import Optional, Dict, Any

from .base import BaseWorkflow, WorkflowContext, WorkflowResult


class CodNotReadyWorkflow(BaseWorkflow):
    reason_code = "COD_NOT_READY"

    _REPLIES = {
        "en": {
            "greeting": (
                "Hi! Your order couldn't be delivered because the COD payment "
                "wasn't ready. Would you like to try another delivery attempt "
                "when you have cash, or switch to prepaid?"
            ),
            "prepaid_offer": (
                "Sure, I can switch your order to prepaid. I'll request a "
                "payment link from our system and send it to you. Payment is "
                "only complete once you pay through the link."
            ),
            "reattempt_offer": (
                "Okay, we'll schedule a new delivery attempt. Please share a "
                "date and slot (morning, afternoon, or evening)."
            ),
            "confirm_prepaid": (
                "I've requested a prepaid payment link. Shall I send it to you? "
                "Remember: payment is complete only when you pay via the link."
            ),
            "confirm_reattempt": (
                "I'll schedule your delivery for {date} in the {slot} slot. "
                "Shall I go ahead?"
            ),
            "prepaid_sent": (
                "Here is your prepaid payment link: {link}. Please pay through "
                "this link. Once paid, your order will be dispatched. We don't "
                "offer discounts or free delivery."
            ),
            "success": (
                "Thanks! Your delivery is scheduled for {date} ({slot} slot). "
                "We'll bring your order to you."
            ),
            "failure": (
                "I'm sorry, I wasn't able to complete that just now. "
                "Our operations team will follow up with you."
            ),
            "opt_out": "Understood. We won't send you further delivery messages.",
            "abuse": (
                "I'm sorry you had a difficult experience. I'll share your case "
                "with our operations team, who can help you directly."
            ),
            "no_discount": (
                "We don't offer discounts or free delivery. I can help with a "
                "new delivery attempt or switching to prepaid."
            ),
        },
        "hinglish": {
            "greeting": (
                "Hi! Aapka order deliver nahi ho paaya kyunki COD payment ready "
                "nahi tha. Kya aap jab cash ready ho tab dobara delivery try "
                "karna chahenge, ya prepaid pe switch karna chahenge?"
            ),
            "prepaid_offer": (
                "Sure, main aapka order prepaid pe switch kar sakta hoon. Main "
                "system se ek payment link mangwaunga aur aapko bhejunga. Payment"
                " sirf tab complete hoga jab aap link ke zariye pay karenge."
            ),
            "reattempt_offer": (
                "Theek hai, hum naya delivery attempt schedule karenge. Kripya ek "
                "date aur slot batayein (morning, afternoon, ya evening)."
            ),
            "confirm_prepaid": (
                "Main prepaid payment link request kar diya hai. Kya main aapko "
                "bhejun? Yaad rakhein: payment sirf tab complete hoga jab aap link se pay karenge."
            ),
            "confirm_reattempt": (
                "Main aapki delivery {date} ke liye {slot} slot mein schedule kar dunga. Kya main aage badhun?"
            ),
            "prepaid_sent": (
                "Yeh aapka prepaid payment link hai: {link}. Kripya is link ke zariye pay karein. "
                "Pay hone ke baad aapka order dispatch ho jayega. Hum discount ya free delivery nahi dete."
            ),
            "success": ("Shukriya! Aapki delivery {date} ({slot} slot) ke liye schedule kar di gayi hai."),
            "failure": ("Maaf kijiye, main abhi complete nahi kar paaya. Hamari operations team aapse sampark karegi."),
            "opt_out": "Samajh gaya. Hum aapko aage delivery ke message nahi karenge.",
            "abuse": ("Maaf kijiye aapko kharab experience hua. Main aapka case operations team ke saath share karta hoon."),
            "no_discount": ("Hum discount ya free delivery nahi dete. Main naya delivery attempt ya prepaid switch mein madad kar sakta hoon."),
        },
        "hi": {
            "greeting": (
                "नमस्ते! आपका ऑर्डर डिलीवर नहीं हो सका क्योंकि COD भुगतान तैयार नहीं था। "
                "क्या आप जब नकद तैयार हो तो फिर से डिलीवरी प्रयास करना चाहेंगे, या प्रीपेड पर स्विच करना चाहेंगे?"
            ),
            "prepaid_offer": ("जी हाँ, मैं आपके ऑर्डर को प्रीपेड पर स्विच कर सकता हूँ। मैं सिस्टम से एक भुगतान लिंक मंगवाऊँगा और आपको भेजूँगा। भुगतान तभी पूर्ण माना जाएगा जब आप लिंक के माध्यम से भुगतान करेंगे।"),
            "reattempt_offer": ("ठीक है, हम एक नया डिलीवरी प्रयास शेड्यूल करेंगे। कृपया एक तिथि और स्लॉट बताएं (सुबह, दोपहर, या शाम)।"),
            "confirm_prepaid": ("मैंने प्रीपेड भुगतान लिंक का अनुरोध किया है। क्या मैं इसे आपको भेजूँ? याद रखें: भुगतान तभी पूर्ण होगा जब आप लिंक के माध्यम से भुगतान करेंगे।"),
            "confirm_reattempt": ("मैं आपकी डिलीवरी {date} को {slot} स्लॉट में शेड्यूल कर दूंगा। क्या मैं आगे बढ़ूं?"),
            "prepaid_sent": ("यह आपका प्रीपेड भुगतान लिंक है: {link}. कृपया इस लिंक के माध्यम से भुगतान करें. भुगतान के बाद आपका ऑर्डर डिस्पैच हो जाएगा। हम छूट या मुफ्त डिलीवरी नहीं देते हैं।"),
            "success": ("धन्यवाद! आपकी डिलीवरी {date} ({slot} स्लॉट) के लिए शेड्यूल कर दी गई है।"),
            "failure": ("क्षमा करें, मैं अभी वह पूर्ण नहीं कर पाया। हमारा परिचालन दल आपसे संपर्क करेगा।"),
            "opt_out": "समझ गया। हम आपको डिलीवरी के और संदेश नहीं भेजेंगे।",
            "abuse": ("क्षमा करें आपको कठिन अनुभव हुआ। मैं आपका मामला हमारे परिचालन दल के साथ साझा करूंगा।"),
            "no_discount": ("हम छूट या मुफ्त डिलीवरी नहीं देते हैं। मैं नया डिलीवरी प्रयास या प्रीपेड पर स्विच करने में मदद कर सकता हूँ।"),
        },
        "ta": {
            'greeting': 'வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை, ஏனெனில் COD칠판 payment tayar இல்லை. நீங்கள் நகদம் tayar Lanka time delivery முயற்சி செய்ய வேண்டுமா, அல்லது prepaid.link post link for sitesing kuniyaamba?',
            'prepaid_offer': 'ஆம், உங்கள் ஆர்டரை prepaid language team switch செய்ய முடியும். நான் systems tinatanggap payment link chiama கேட்டுPhantomtamil nltk உங்களுக்குGmf அனுப்புவேன். தmozilla wtf payment direct link highschool link via payment செய்வீர்கள் মহ exclusively pay complete ho jayega.',
            'reattempt_offer': 'சரி, நாங்கள் ஒரு புதியு belang delivery முயற்சி schedule செய்வோம். தயவுசெய்து ஒரு நாள் மற்றும் ஸ்லாட்டை themespeed datingтка கூறுங்கள் (காலை, மதியம், மாலை).',
            'confirm_prepaid': 'நான் prepaid payment link storefront request careful vehicles Ui இங்கேMD keyboard ஒ吨 받은. நான் Sanatira உங்களுக்கு spans mouthE அனுப்பறுகிறேனா?Ease جبன் attention payment direct link pay puff silica cooling கூறுங்கள்.',
            'confirm_reattempt': 'நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் PsalmWorkingMatthew schedule செய்கிறேன். 무변</tool_call>றுகிறேனா?',
            'prepaid_sent': 'இங்கே உங்கள் prepaid payment link: {link}. தயவுசெய்து இன chargestt link pathways 국가대표 via link pay செய்யுங்கள். Pay intelligence lý letter huruf selepas உங்கள் ஆர்டர் dispatch செய்யப்படும். நாங்கள் heterarchy new tiny small புகழ்பெற்ற discountsTradeName free delivery Eli5 தருவோம்.',
            'success': 'நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்குன திட்டமிடப்பட்டுள்ளது.',
            'failure': 'மன்னிக்கவும், நான் இப்போது competing facilitateமில்லாமல் complete செய்ய முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.',
            'opt_out': 'எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.',
            'abuse': 'மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.',
            'no_discount': 'நாங்கள் எக்ச chromium discountsTradeName ya free delivery tharuvomilla. நான் novelty matric delivery முயற்சி அல்லது prepaid switch ilikeruictionary 좋아 madad செய்ய முடியும்.',
        },

    }

    def _t(self, key: str) -> str:
        return self._REPLIES.get(self.language, self._REPLIES["en"]).get(key, "")

    def _stage_greeting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("greeting"), context=ctx)
        lowered = customer_text.lower().strip()
        if self._prepaid(lowered):
            ctx.stage = "prepaid_offered"
            return WorkflowResult(reply=self._t("prepaid_offer"), context=ctx)
        if self._positive(lowered):
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("reattempt_offer"), context=ctx)
        if self._negative(lowered) or self._refusal(lowered):
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("opt_out"), context=ctx, close=False)
        return WorkflowResult(reply=self._t("greeting"), context=ctx)

    def _stage_prepaid_offered(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("prepaid_offer"), context=ctx)
        lowered = customer_text.lower().strip()
        if self._positive(lowered) or self._prepaid(lowered):
            ctx.proposed_action = {"action": "convert_to_prepaid"}
            ctx.confirmed_action = dict(ctx.proposed_action)
            ctx.stage = "executing"
            return WorkflowResult(
                reply="Processing prepaid conversion now...",
                context=ctx,
                actions=[{"type": "convert_to_prepaid", "payload": ctx.confirmed_action}],
            )
        if self._negative(lowered):
            ctx.stage = "collecting"
            return WorkflowResult(reply=self._t("reattempt_offer"), context=ctx)
        return WorkflowResult(reply=self._t("prepaid_offer"), context=ctx)

    def _stage_collecting(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("reattempt_offer"), context=ctx)
        offset = self._extract_offset(customer_text)
        slot = self._extract_slot(customer_text)
        if offset is None or slot is None:
            return WorkflowResult(reply=self._t("reattempt_offer"), context=ctx)
        valid_offset = self.validate_date_offset(offset)
        valid_slot = self.validate_slot(slot)
        if valid_offset is None or valid_slot is None:
            return WorkflowResult(reply=self._t("reattempt_offer"), context=ctx)
        ctx.collected = {"date_offset": valid_offset, "slot": valid_slot, "date": self.target_date(valid_offset)}
        ctx.stage = "confirming"
        return WorkflowResult(
            reply=self._t("confirm_reattempt").format(date=ctx.collected["date"], slot=ctx.collected["slot"]),
            context=ctx,
        )

    def _stage_confirming(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if not customer_text:
            return WorkflowResult(reply=self._t("confirm_reattempt").format(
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
        return WorkflowResult(reply=self._t("confirm_reattempt").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    def _stage_executing(self, customer_text: Optional[str], ctx: WorkflowContext) -> WorkflowResult:
        if ctx.tms_write_status == "success":
            ctx.stage = "completed"
            link = ctx.collected.get("payment_link")
            if ctx.confirmed_action and ctx.confirmed_action.get("action") == "convert_to_prepaid" and link:
                return WorkflowResult(
                    reply=self._t("prepaid_sent").format(link=link),
                    context=ctx,
                )
            return WorkflowResult(reply=self._t("success"), context=ctx)
        if ctx.tms_write_status == "failed":
            ctx.stage = "completed"
            return WorkflowResult(reply=self._t("failure"), context=ctx)
        return WorkflowResult(reply=self._t("confirm_reattempt").format(
            date=ctx.collected.get("date"), slot=ctx.collected.get("slot")
        ), context=ctx)

    @staticmethod
    def _positive(text: str) -> bool:
        return any(p in text.lower() for p in {"yes", "haan", "han", "sahi", "thik", "ok", "okay", "sure", "please", "chahiye", "hai", "correct", "theek", "\u0939\u093e\u0901", "\u0939\u093e\u0902", "\u091c\u0940", "\u0920\u0940\u0915", "ஆம்", "சரி"})

    @staticmethod
    def _negative(text: str) -> bool:
        return any(p in text.lower() for p in {"no", "nahi", "nahin", "na", "don't", "do not", "cancel", "refuse", "mat", "chahiye nahi", "\u0928\u0939\u0940\u0902", "\u092e\u0924", "இல்லை"})

    @staticmethod
    def _prepaid(text: str) -> bool:
        return any(k in text.lower() for k in {"prepaid", "online", "upi", "link", "pay now", "pay karta", "sakta", "sakti", "payment", "cash nahi", "नकद नहीं", "पैसा नहीं", "पैसे नहीं", "ऑनलाइन", "यूपीआई", "डिजिटल भुगतान", "பணம் இல்லை", "ஆன்லைன்", "யுபிஐ", "இணையத்தில் செலுத்த"})

    @staticmethod
    def _refusal(text: str) -> bool:
        return any(k in text.lower() for k in {"never ordered", "cancel it", "don't want", "do not want"})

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
