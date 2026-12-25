import json
import os
import unittest
from unittest.mock import Mock, patch

from app.core import ChaparinoHub


def _json_response(payload, status_code=200):
    response = Mock()
    response.status_code = status_code
    response.json.return_value = payload
    return response


class FarazSmsProviderTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {
                "FARAZSMS_KEY": "test-faraz-key",
                "FARAZSMS_LINE": "3000505",
                "FARAZSMS_PATTERN_CODE": "otp-pattern",
            },
            clear=False,
        )
        self.env.start()
        self.hub = ChaparinoHub()

    def tearDown(self):
        self.env.stop()

    @patch("app.core.requests.post")
    def test_simple_sms_posts_expected_endpoint_headers_and_payload(self, mock_post):
        mock_post.return_value = _json_response(
            {"status": "success", "message": "", "data": {"id": 1, "type": "simple"}}
        )

        result = self.hub.send_farazsms("09120000000", "hello from chaparino")

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://api.farazsms.com/ws/v1/sms/simple")
        self.assertEqual(kwargs["headers"]["Api-Key"], "test-faraz-key")
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        self.assertEqual(kwargs["headers"]["Accept"], "application/json")
        self.assertEqual(
            kwargs["json"],
            {
                "text": "hello from chaparino",
                "recipients": ["09120000000"],
                "line_number": "3000505",
                "number_format": "english",
            },
        )
        self.assertEqual(kwargs["timeout"], 10)
        self.assertEqual(result["status"], "success")

    @patch("app.core.requests.post")
    def test_simple_sms_normalizes_phone_without_leading_zero(self, mock_post):
        mock_post.return_value = _json_response({"status": "success"})

        self.hub.send_farazsms("9120000000", "normalized")

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["recipients"], ["09120000000"])

    @patch("app.core.requests.post")
    def test_pattern_sms_posts_expected_endpoint_headers_and_payload(self, mock_post):
        mock_post.return_value = _json_response(
            {"status": "success", "message": "", "data": {"id": 2, "type": "pattern"}}
        )

        result = self.hub.send_farazsms_pattern("09120000000", {"var1": "1"})

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://api.farazsms.com/ws/v1/sms/pattern")
        self.assertEqual(kwargs["headers"]["Api-Key"], "test-faraz-key")
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        self.assertEqual(kwargs["headers"]["Accept"], "application/json")
        self.assertEqual(
            kwargs["json"],
            {
                "code": "otp-pattern",
                "attributes": {"var1": "1"},
                "recipient": "09120000000",
                "line_number": "3000505",
                "number_format": "english",
            },
        )
        self.assertEqual(result["status"], "success")

    @patch("app.core.requests.post")
    def test_pattern_sms_accepts_explicit_code_and_stringifies_attributes(self, mock_post):
        mock_post.return_value = _json_response({"status": "success"})

        self.hub.send_farazsms_pattern(
            "989120000000", {"code": 2829}, code="custom-pattern"
        )

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["code"], "custom-pattern")
        self.assertEqual(payload["attributes"], {"code": "2829"})
        self.assertEqual(payload["recipient"], "09120000000")

    @patch("app.core.requests.post")
    def test_simple_sms_returns_api_error_payload(self, mock_post):
        mock_post.return_value = _json_response(
            {"status": "error", "message": "Api-Key not valid", "data": None},
            status_code=401,
        )

        result = self.hub.send_farazsms("09120000000", "hello")

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["message"], "Api-Key not valid")

    @patch("app.core.requests.post")
    def test_pattern_sms_returns_api_error_payload(self, mock_post):
        mock_post.return_value = _json_response(
            {"status": "error", "message": "Auth required", "data": None},
            status_code=401,
        )

        result = self.hub.send_farazsms_pattern("09120000000", {"var1": "1"})

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["message"], "Auth required")

    @patch("app.core.requests.post")
    def test_non_json_response_raises_value_error(self, mock_post):
        response = Mock()
        response.status_code = 502
        response.json.side_effect = ValueError("No JSON")
        mock_post.return_value = response

        with self.assertRaises(ValueError) as ctx:
            self.hub.send_farazsms("09120000000", "hello")

        self.assertIn("non-JSON", str(ctx.exception))
        self.assertIn("502", str(ctx.exception))

    @patch("app.core.requests.post")
    def test_request_exception_is_propagated(self, mock_post):
        mock_post.side_effect = TimeoutError("Faraz SMS timed out")

        with self.assertRaises(TimeoutError):
            self.hub.send_farazsms("09120000000", "hello")


class ExistingSmsProviderTests(unittest.TestCase):
    @patch.dict(
        os.environ,
        {"SMS_IR_KEY": "sms-ir-key", "SMS_IR_LINE": "3000123"},
        clear=False,
    )
    @patch("app.core.requests.post")
    def test_sms_ir_send_still_uses_original_endpoint(self, mock_post):
        mock_post.return_value = _json_response({"status": 1})
        hub = ChaparinoHub()

        hub.send_sms("09120000000", "legacy")

        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://api.sms.ir/v1/send/bulk")
        self.assertEqual(kwargs["headers"]["X-API-KEY"], "sms-ir-key")
        self.assertEqual(kwargs["json"]["mobiles"], ["09120000000"])


class FarazSmsRouteTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {
                "CHAPARINO_CLIENTS": json.dumps({"client-name": "secure_api_key_here"}),
                "FARAZSMS_KEY": "test-faraz-key",
                "FARAZSMS_LINE": "3000505",
                "FARAZSMS_PATTERN_CODE": "otp-pattern",
            },
            clear=False,
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()

    @patch("app.main.hub.send_farazsms_pattern")
    @patch("app.main.hub.send_farazsms")
    @patch("app.main.hub.send_sms")
    def test_single_send_otp_uses_pattern_when_configured(
        self, mock_sms, mock_simple, mock_pattern
    ):
        from fastapi.testclient import TestClient
        from app.main import app, hub

        hub.farazsms_pattern = "otp-pattern"
        mock_pattern.return_value = {"status": "success"}
        client = TestClient(app)

        response = client.post(
            "/send/single",
            headers={"X-API-Key": "secure_api_key_here"},
            data={
                "provider": "farazsms",
                "template": "otp",
                "phone": "09120000000",
                "params": json.dumps({"code": "2829"}),
            },
        )

        self.assertEqual(response.status_code, 200)
        mock_pattern.assert_called_once_with("09120000000", {"code": "2829"})
        mock_simple.assert_not_called()
        mock_sms.assert_not_called()

    @patch("app.main.hub.send_farazsms_pattern")
    @patch("app.main.hub.send_farazsms")
    @patch("app.main.hub.send_sms")
    def test_single_send_non_otp_uses_simple_sms(
        self, mock_sms, mock_simple, mock_pattern
    ):
        from fastapi.testclient import TestClient
        from app.main import app

        mock_simple.return_value = {"status": "success"}
        client = TestClient(app)

        response = client.post(
            "/send/single",
            headers={"X-API-Key": "secure_api_key_here"},
            data={
                "provider": "farazsms",
                "template": "welcome",
                "phone": "09120000000",
                "params": json.dumps({"name": "Ali"}),
            },
        )

        self.assertEqual(response.status_code, 200)
        mock_simple.assert_called_once()
        self.assertEqual(mock_simple.call_args.args[0], "09120000000")
        mock_pattern.assert_not_called()
        mock_sms.assert_not_called()

    @patch("app.main.hub.send_sms")
    def test_single_send_sms_provider_still_routes_to_sms_ir(self, mock_sms):
        from fastapi.testclient import TestClient
        from app.main import app

        mock_sms.return_value = {"status": 1}
        client = TestClient(app)

        response = client.post(
            "/send/single",
            headers={"X-API-Key": "secure_api_key_here"},
            data={
                "provider": "sms",
                "template": "welcome",
                "phone": "09120000000",
                "params": json.dumps({"name": "Ali"}),
            },
        )

        self.assertEqual(response.status_code, 200)
        mock_sms.assert_called_once()


if __name__ == "__main__":
    unittest.main()
