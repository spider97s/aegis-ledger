import builtins
import json
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.api.routes.error_mapping import ERROR_STATUS, status_for_error
from app.api.routes.error_responses import problem_responses
from app.api.routes.exception_handlers import (
    PROBLEM_MEDIA_TYPE,
    application_error_handler,
    application_error_response,
    http_error_handler,
    problem_response,
    register_exception_handlers,
    unexpected_error_handler,
    validation_error_handler,
)
from app.core.logging_config import JsonFormatter, request_id_var
from app.exceptions.account import AccountOwnershipError
from app.exceptions.base import ApplicationError
from app.exceptions.idempotency import IdempotencyStateError
from app.middleware.logging_middleware import logging_middleware

HANDLER_LOGGER = "app.api.routes.exception_handlers"


def make_request() -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
        }
    )


class TestErrorMappingFallback(unittest.TestCase):
    def test_missing_base_mapping_defaults_to_internal_server_error(self):
        # O fallback deve continuar seguro se uma configuração futura
        # remover acidentalmente o mapeamento da classe base.
        incomplete_mapping = {
            cls: status
            for cls, status in ERROR_STATUS.items()
            if cls is not ApplicationError
        }
        with patch.dict(ERROR_STATUS, incomplete_mapping, clear=True):
            self.assertEqual(status_for_error(ApplicationError()), 500)

        self.assertEqual(ERROR_STATUS[ApplicationError], 500)


class TestHTTPStatusFallbacks(unittest.TestCase):
    def test_openapi_accepts_nonstandard_error_status(self):
        responses = problem_responses(599)

        self.assertEqual(set(responses), {599})
        self.assertEqual(responses[599]["description"], "HTTP Error")
        schema = responses[599]["content"][PROBLEM_MEDIA_TYPE]["schema"]
        self.assertEqual(schema["type"], "object")
        self.assertIn("code", schema["properties"])

    def test_problem_response_has_generic_title_for_nonstandard_status(self):
        request = make_request()
        response = problem_response(
            request,
            status=599,
            code="UPSTREAM_TIMEOUT",
            detail="SENSITIVE_UPSTREAM_DETAIL",
        )
        payload = json.loads(response.body)

        self.assertEqual(response.status_code, 599)
        self.assertEqual(response.media_type, PROBLEM_MEDIA_TYPE)
        self.assertEqual(payload["title"], "Request Error")
        self.assertEqual(payload["status"], 599)
        self.assertEqual(payload["code"], "UPSTREAM_TIMEOUT")
        self.assertEqual(payload["detail"], "Erro interno do servidor.")
        self.assertEqual(payload["request_id"], response.headers["X-Request-ID"])
        self.assertNotIn("SENSITIVE_UPSTREAM_DETAIL", response.body.decode())

    def test_statuses_without_body_preserve_headers_without_json(self):
        for status in (103, 204, 205, 304):
            with self.subTest(status=status):
                request = make_request()
                expected_request_id = str(uuid4())
                request.state.request_id = expected_request_id

                response = problem_response(
                    request,
                    status=status,
                    code="NO_BODY",
                    detail="Não deve ser serializado.",
                    headers={
                        "X-Custom": "preserved",
                        "Content-Type": "application/json",
                        "X-Request-ID": "invalid-old-request-id",
                        "Content-Length": "999",
                    },
                )

                self.assertEqual(response.status_code, status)
                self.assertEqual(response.body, b"")
                self.assertEqual(response.headers["X-Custom"], "preserved")
                self.assertEqual(response.headers["X-Request-ID"], expected_request_id)
                self.assertNotIn("content-type", response.headers)
                self.assertNotEqual(response.headers.get("content-length"), "999")


class TestIdempotencyErrorLogging(unittest.TestCase):
    def test_known_idempotency_reasons_are_logged_but_not_returned(self):
        reasons = (
            "missing_record",
            "missing_completed_at",
            "missing_response_body",
            "missing_status_code",
            "invalid_status_code",
            "invalid_response_body",
        )
        for reason in reasons:
            with self.subTest(reason=reason):
                request = make_request()
                error = IdempotencyStateError(details={"reason": reason})

                with self.assertLogs(HANDLER_LOGGER, level="ERROR") as captured:
                    response = application_error_response(request, error)

                self.assertEqual(response.status_code, 500)
                payload = json.loads(response.body)
                self.assertEqual(payload["code"], "IDEMPOTENCY_STATE_ERROR")
                self.assertEqual(payload["detail"], "Erro interno do servidor.")
                self.assertNotIn("error_reason", payload)
                self.assertNotIn("details", payload)
                self.assertNotIn(reason, response.body.decode())

                self.assertEqual(len(captured.records), 1)
                record = captured.records[0]
                log = json.loads(JsonFormatter().format(record))

                self.assertEqual(record.error_reason, reason)
                self.assertEqual(log["error_reason"], reason)
                self.assertEqual(log["error_code"], "IDEMPOTENCY_STATE_ERROR")
                self.assertEqual(log["request_id"], payload["request_id"])
                self.assertIsNone(record.exc_info)

    def test_unrecognized_or_non_string_reasons_are_not_logged(self):
        for reason in ("PRIVATE_REASON_VALUE", 123, None):
            with self.subTest(reason=reason):
                request = make_request()
                error = IdempotencyStateError(details={"reason": reason})

                with self.assertLogs(HANDLER_LOGGER, level="ERROR") as captured:
                    response = application_error_response(request, error)

                record = captured.records[0]
                log = JsonFormatter().format(record)
                self.assertEqual(response.status_code, 500)
                self.assertFalse(hasattr(record, "error_reason"))
                self.assertNotIn("error_reason", log)
                self.assertNotIn("PRIVATE_REASON_VALUE", log)
                self.assertNotIn("PRIVATE_REASON_VALUE", response.body.decode())


class TestOptionalSQLAlchemyHandler(unittest.TestCase):
    def test_sqlalchemy_absent_preserves_general_handlers(self):
        app = FastAPI()
        real_import = builtins.__import__

        def import_without_sqlalchemy(name, *args, **kwargs):
            if name == "sqlalchemy.exc":
                raise ModuleNotFoundError(
                    "No module named 'sqlalchemy'", name="sqlalchemy"
                )
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", new=import_without_sqlalchemy):
            register_exception_handlers(app)

        self.assertIs(
            app.exception_handlers[ApplicationError], application_error_handler
        )
        self.assertIs(
            app.exception_handlers[RequestValidationError], validation_error_handler
        )
        self.assertIs(app.exception_handlers[HTTPException], http_error_handler)
        self.assertIs(app.exception_handlers[Exception], unexpected_error_handler)
        self.assertFalse(
            any(
                getattr(key, "__name__", None) == "SQLAlchemyError"
                for key in app.exception_handlers
            )
        )

    def test_sqlalchemy_internal_import_failure_is_not_swallowed(self):
        app = FastAPI()
        real_import = builtins.__import__
        failure = ModuleNotFoundError(
            "Dependency absent", name="missing_sqlalchemy_dependency"
        )

        def import_with_missing_dependency(name, *args, **kwargs):
            if name == "sqlalchemy.exc":
                raise failure
            return real_import(name, *args, **kwargs)

        with (
            patch("builtins.__import__", new=import_with_missing_dependency),
            self.assertRaises(ModuleNotFoundError) as exc,
        ):
            register_exception_handlers(app)

        self.assertIs(exc.exception, failure)
        self.assertEqual(exc.exception.name, "missing_sqlalchemy_dependency")
        self.assertIsNot(
            app.exception_handlers.get(Exception), unexpected_error_handler
        )


class TestMiddlewareApplicationError(unittest.IsolatedAsyncioTestCase):
    async def test_application_error_from_inner_middleware_is_handled(self):
        request = make_request()
        call_next = AsyncMock(side_effect=AccountOwnershipError())
        previous_token = request_id_var.set("outer-context")

        try:
            with self.assertLogs(HANDLER_LOGGER, level="WARNING") as captured:
                response = await logging_middleware(request, call_next)

            payload = json.loads(response.body)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(payload["code"], "ACCOUNT_OWNERSHIP_REQUIRED")
            self.assertEqual(payload["request_id"], response.headers["X-Request-ID"])
            self.assertEqual(payload["request_id"], request.state.request_id)
            self.assertEqual(request_id_var.get(), "outer-context")
            call_next.assert_awaited_once_with(request)

            record = captured.records[0]
            self.assertEqual(record.event, "application_error")
            self.assertEqual(record.error_code, "ACCOUNT_OWNERSHIP_REQUIRED")
            self.assertEqual(record.request_id, payload["request_id"])
        finally:
            request_id_var.reset(previous_token)
