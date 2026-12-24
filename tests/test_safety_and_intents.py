import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.agents.llm import StubProvider, detect_language_stub
from backend.app.api.middleware.auth import ApiKeyMiddleware
from backend.app.config import settings
from backend.app.database import crud
from backend.app.integrations.telephony import MockTelephonyAdapter, OutboundCallingService
from backend.app.security.pii import contains_prohibited_promise, is_stop_request, mask_customer_context, mask_customer_text


class LanguageAndSafetyTests(unittest.TestCase):
    def setUp(self):
        self.provider = StubProvider()

    def test_native_script_language_detection(self):
        self.assertEqual(detect_language_stub("हाँ, कल शाम ठीक है"), "hi")
        self.assertEqual(detect_language_stub("ஆம், நாளை மாலை சரி"), "ta")
        self.assertEqual(detect_language_stub("Haan, kal shaam theek hai"), "hinglish")

    def test_redirect_detected_without_affecting_delivery_yes(self):
        result = self.provider.analyze("Aaj match kaun jeeta?", {"reason_code": "CUSTOMER_NOT_REACHABLE"})
        self.assertEqual(result.intent, "redirect")
        result = self.provider.analyze("हाँ, कल शाम", {"reason_code": "CUSTOMER_NOT_REACHABLE"})
        self.assertEqual(result.intent, "collect_slot")

    def test_prepaid_intent_in_native_scripts(self):
        hindi = self.provider.analyze("क्या मैं ऑनलाइन भुगतान कर सकता हूँ?", {"reason_code": "COD_NOT_READY"})
        tamil = self.provider.analyze("பணம் இல்லை, ஆன்லைனில் செலுத்தலாமா?", {"reason_code": "COD_NOT_READY"})
        self.assertEqual(hindi.intent, "prepaid")
        self.assertEqual(tamil.intent, "prepaid")

    def test_prohibited_promise_detection_multilingual(self):
        for phrase in ("Please give me a refund", "मुझे छूट दे दीजिए", "தள்ளுபடி கொடுங்கள்"):
            with self.subTest(phrase=phrase):
                self.assertTrue(contains_prohibited_promise(phrase))

    def test_customer_address_is_removed_from_external_model_context(self):
        address_text = "Flat 302, Green Park Extension, near SBI, pincode 500032"
        self.assertNotIn("Green Park", mask_customer_text(address_text))
        masked = mask_customer_context({
            "text": address_text,
            "collected_info": {"line1": "Flat 302 Green Park", "landmark": "SBI ATM", "pincode": "500032"},
        })
        self.assertNotIn("Green Park", str(masked))
        self.assertNotIn("500032", str(masked))

    def test_stop_detection_and_telephony_opt_out_wording(self):
        self.assertTrue(is_stop_request("STOP"))
        self.assertTrue(is_stop_request("செய்தி அனுப்பாதீர்கள்"))
        self.assertFalse(is_stop_request("stop wasting my time"))

    def test_tamil_workflow_strings_are_native_and_clean(self):
        from backend.app.agents.workflows.cod_not_ready import CodNotReadyWorkflow
        from backend.app.agents.workflows.not_reachable import NotReachableWorkflow
        from backend.app.agents.workflows.refused import RefusedWorkflow
        reply = CodNotReadyWorkflow(language="ta")._t("greeting")
        self.assertIn("வணக்கம்", reply)
        self.assertNotIn("Gmf", reply)
        self.assertNotIn("Mozilla", reply)
        self.assertEqual(NotReachableWorkflow._extract_offset("நாளை மாலை"), 1)
        self.assertEqual(NotReachableWorkflow._extract_slot("நாளை மாலை"), "evening")
        self.assertEqual(NotReachableWorkflow._extract_offset("परसों शाम"), 2)
        self.assertEqual(NotReachableWorkflow._extract_slot("कल सुबह"), "morning")
        self.assertTrue(NotReachableWorkflow._positive("हाँ, सही है"))
        self.assertTrue(RefusedWorkflow._positive("हाँ, सही है"))

    def test_api_key_middleware_blocks_unauthenticated_operations(self):
        app = FastAPI()
        app.add_middleware(ApiKeyMiddleware)
        app.get("/api/private")(lambda: {"ok": True})
        previous = settings.api_key
        settings.api_key = "synthetic-test-key"
        try:
            client = TestClient(app)
            self.assertEqual(client.get("/api/private").status_code, 401)
            response = client.get("/api/private", headers={"X-API-Key": "synthetic-test-key"})
            self.assertEqual(response.status_code, 200)
        finally:
            settings.api_key = previous

    def test_outbound_flag_false_keeps_only_mock_telephony(self):
        service = OutboundCallingService()
        previous = settings.outbound_calls_enabled
        old_opted_out, old_recent, old_record = crud.is_opted_out, crud.has_recent_call, crud.record_call_log
        settings.outbound_calls_enabled = False
        crud.is_opted_out = lambda phone, awb: False
        crud.has_recent_call = lambda awb, within_minutes: False
        crud.record_call_log = lambda **kwargs: 1
        try:
            allowed, reason = service.should_call("9000000000", "EVAL-AWB")
            self.assertTrue(allowed)
            self.assertEqual(reason, "mock_only")
            self.assertIsInstance(service.adapter, MockTelephonyAdapter)
            result = service.initiate_outbound_call("9000000000", "EVAL-AWB")
            self.assertEqual(result.status.value, "answered")
            self.assertEqual(result.phone_masked, "90******00")
        finally:
            settings.outbound_calls_enabled = previous
            crud.is_opted_out, crud.has_recent_call, crud.record_call_log = old_opted_out, old_recent, old_record


if __name__ == "__main__":
    unittest.main()
