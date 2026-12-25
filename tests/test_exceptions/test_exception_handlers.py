import unittest
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from app.api.routes.exception_handlers import (
    PROBLEM_MEDIA_TYPE,
    application_error_response,
    register_exception_handlers,
)
from app.exceptions.auth import InvalidCredentialsError
from app.exceptions.infrastructure import DatabaseUnavailableError
from app.exceptions.rate_limit import RateLimitExceededError
from app.exceptions.transaction import InsufficientBalanceError

try:
    from sqlalchemy.exc import IntegrityError
except ModuleNotFoundError:
    IntegrityError = None


class TestExceptionHandlers(unittest.TestCase):
    def setUp(self):
        app = FastAPI(debug=False)
        register_exception_handlers(app)
        self.request_id = str(uuid4())

        @app.middleware("http")
        async def request_context(request: Request, call_next):
            request.state.request_id = self.request_id
            if request.url.path == "/middleware-limit":
                return application_error_response(
                    request, RateLimitExceededError(retry_after=12)
                )
            return await call_next(request)

        @app.get("/balance")
        def balance():
            raise InsufficientBalanceError(details={"password": "SECRET_VALUE"})

        @app.get("/auth")
        def auth():
            raise InvalidCredentialsError()

        @app.get("/legacy")
        def legacy():
            raise HTTPException(
                401,
                "Credenciais inválidas.",
                headers={"WWW-Authenticate": 'Bearer realm="api"'},
            )

        @app.get("/limit")
        def limit():
            raise RateLimitExceededError(retry_after=30)

        @app.get("/validate/{number}")
        def validate(number: int):
            return {"number": number}

        @app.get("/database-unavailable")
        def database_unavailable():
            raise DatabaseUnavailableError("PRIVATE_CONNECTION_STRING")

        @app.get("/legacy-internal")
        def legacy_internal():
            raise HTTPException(500, "PRIVATE_TOKEN")

        @app.get("/unexpected")
        def unexpected():
            raise RuntimeError("PRIVATE_STACK_SECRET")

        @app.get("/raw-database")
        def raw_database():
            if IntegrityError is not None:
                raise IntegrityError(
                    "INSERT SQL_SECRET",
                    {"password": "DB_PRIVATE"},
                    Exception("driver secret"),
                )

        self.client = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def assert_problem(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertTrue(response.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE))
        data = response.json()
        self.assertEqual(data["status"], status)
        self.assertEqual(data["code"], code)
        self.assertEqual(data["request_id"], self.request_id)
        self.assertEqual(response.headers["x-request-id"], self.request_id)
        UUID(data["request_id"])
        self.assertEqual(data["instance"], f"urn:uuid:{self.request_id}")
        self.assertTrue(data["type"].startswith("urn:sistemabanco:problem:"))
        self.assertIsNotNone(datetime.fromisoformat(data["timestamp"]).tzinfo)
        return data

    def test_business_error_and_private_details(self):
        with self.assertLogs("app.api.routes.exception_handlers", "INFO") as captured:
            response = self.client.get("/balance")
        data = self.assert_problem(response, 422, "INSUFFICIENT_BALANCE")
        self.assertEqual(data["detail"], "Saldo indisponível")
        self.assertNotIn("SECRET_VALUE", response.text)
        self.assertNotIn("details", data)
        record = captured.records[0]
        self.assertEqual(record.request_id, self.request_id)
        self.assertEqual(record.error_code, "INSUFFICIENT_BALANCE")
        self.assertEqual(record.route, "/balance")

    def test_auth_header_and_legacy_header(self):
        for path, code in [
            ("/auth", "INVALID_CREDENTIALS"),
            ("/legacy", "UNAUTHORIZED"),
        ]:
            response = self.client.get(path)
            self.assert_problem(response, 401, code)
            self.assertTrue(response.headers["www-authenticate"].startswith("Bearer"))
        self.assertEqual(
            self.client.get("/legacy").headers["www-authenticate"], 'Bearer realm="api"'
        )

    def test_limit_and_middleware(self):
        for path, seconds in [("/limit", "30"), ("/middleware-limit", "12")]:
            response = self.client.get(path)
            self.assert_problem(response, 429, "RATE_LIMIT_EXCEEDED")
            self.assertEqual(response.headers["retry-after"], seconds)
            self.assertEqual(response.json()["retry_after"], int(seconds))

    def test_native_404_and_405(self):
        self.assert_problem(self.client.get("/not-defined"), 404, "NOT_FOUND")
        response = self.client.post("/balance")
        self.assert_problem(response, 405, "METHOD_NOT_ALLOWED")
        self.assertIn("GET", response.headers["allow"])

    def test_request_validation_does_not_expose_input(self):
        response = self.client.get("/validate/PRIVATE_PASSWORD")
        data = self.assert_problem(response, 422, "REQUEST_VALIDATION_ERROR")
        self.assertEqual(data["errors"][0]["location"], ["path", "number"])
        self.assertNotIn("PRIVATE_PASSWORD", response.text)
        self.assertNotIn("input", data["errors"][0])
        self.assertNotIn("ctx", data["errors"][0])

    def test_server_details_are_hidden(self):
        for path, status, code, forbidden in [
            (
                "/database-unavailable",
                503,
                "DATABASE_UNAVAILABLE",
                "PRIVATE_CONNECTION_STRING",
            ),
            ("/legacy-internal", 500, "INTERNAL_SERVER_ERROR", "PRIVATE_TOKEN"),
            ("/unexpected", 500, "INTERNAL_SERVER_ERROR", "PRIVATE_STACK_SECRET"),
        ]:
            with (
                self.subTest(path=path),
                self.assertLogs(
                    "app.api.routes.exception_handlers", "ERROR"
                ) as captured,
            ):
                response = self.client.get(path)
                self.assert_problem(response, status, code)
                self.assertNotIn(forbidden, response.text)
                self.assertNotIn(forbidden, str(captured.output))
                self.assertTrue(hasattr(captured.records[0], "error_frames"))
                self.assertIsNone(captured.records[0].exc_info)

    @unittest.skipIf(IntegrityError is None, "SQLAlchemy indisponível")
    def test_untranslated_sqlalchemy_error(self):
        response = self.client.get("/raw-database")
        self.assert_problem(response, 500, "DATA_INTEGRITY_ERROR")
        self.assertNotIn("SQL_SECRET", response.text)
        self.assertNotIn("DB_PRIVATE", response.text)

    def test_fallback_request_id(self):
        app = FastAPI()
        register_exception_handlers(app)
        with TestClient(app) as client:
            response = client.get("/unknown")
            request_id = response.json()["request_id"]
            UUID(request_id)
            self.assertEqual(response.headers["x-request-id"], request_id)
