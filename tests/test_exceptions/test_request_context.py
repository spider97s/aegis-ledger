import json
import unittest

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.api.routes.exception_handlers import (
    application_error_response,
    register_exception_handlers,
)
from app.core.logging_config import JsonFormatter
from app.exceptions.rate_limit import RateLimitExceededError
from app.exceptions.transaction import InsufficientBalanceError
from app.middleware.logging_middleware import logging_middleware


class TestRequestContext(unittest.TestCase):
    def setUp(self):
        app = FastAPI(debug=False)
        register_exception_handlers(app)

        @app.middleware("http")
        async def limiter(request: Request, call_next):
            if request.url.path == "/blocked":
                return application_error_response(
                    request, RateLimitExceededError(retry_after=5)
                )
            return await call_next(request)

        # Mesmo princípio usado pela factory: logging é o middleware externo.
        app.middleware("http")(logging_middleware)

        @app.get("/business")
        def business():
            raise InsufficientBalanceError()

        @app.get("/unexpected")
        def unexpected():
            raise RuntimeError("SENSITIVE_VALUE")

        @app.get("/success")
        def success():
            return {"ok": True}

        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_request_id_error_header_body_and_log_match(self):
        for path, status, code in [
            ("/business", 422, "INSUFFICIENT_BALANCE"),
            ("/blocked", 429, "RATE_LIMIT_EXCEEDED"),
            ("/unexpected", 500, "INTERNAL_SERVER_ERROR"),
            ("/not-found", 404, "NOT_FOUND"),
        ]:
            with (
                self.subTest(path=path),
                self.assertLogs(
                    "app.api.routes.exception_handlers", "INFO"
                ) as captured,
            ):
                response = self.client.get(path)
                self.assertEqual(response.status_code, status)
                data = response.json()
                self.assertEqual(data["code"], code)
                self.assertEqual(response.headers["x-request-id"], data["request_id"])
                self.assertEqual(len(captured.records), 1)
                record = captured.records[0]
                logged = json.loads(JsonFormatter().format(record))
                self.assertEqual(logged["request_id"], data["request_id"])
                self.assertEqual(logged["error_code"], code)
                self.assertIsNone(record.exc_info)
                self.assertNotIn("SENSITIVE_VALUE", response.text)
                self.assertNotIn("SENSITIVE_VALUE", json.dumps(logged))
                if status == 429:
                    self.assertEqual(data["retry_after"], 5)
                    self.assertEqual(response.headers["retry-after"], "5")
                if status == 500:
                    self.assertIn("error_frames", logged)

    def test_success_has_request_id_and_access_log(self):
        with self.assertLogs("app.middleware.logging_middleware", "INFO") as captured:
            response = self.client.get("/success")
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.path, "/success")
        self.assertEqual(record.status_code, 200)
