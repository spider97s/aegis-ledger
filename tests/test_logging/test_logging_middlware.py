import io
import json
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.logging_config import JsonFormatter
from app.middleware.logging_middleware import logging_middleware


def create_test_app():
    app = FastAPI()
    app.middleware("http")(logging_middleware)

    @app.get("/test")
    def test_route():
        return {"message": "success"}

    return app


def test_middleware_returns_request_id():
    app = create_test_app()
    client = TestClient(app)

    response = client.get("/test")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Request-ID"]


def test_middleware_generates_valid_uuid():
    import uuid

    app = create_test_app()
    client = TestClient(app)

    response = client.get("/test")

    request_id = response.headers["X-Request-ID"]

    # Não deve lançar ValueError se for um UUID válido.
    uuid.UUID(request_id)


def test_middleware_generates_different_ids_for_requests():
    app = create_test_app()
    client = TestClient(app)

    response_one = client.get("/test")
    response_two = client.get("/test")

    request_id_one = response_one.headers["X-Request-ID"]
    request_id_two = response_two.headers["X-Request-ID"]

    assert request_id_one != request_id_two


def test_middleware_logs_successful_request(caplog):
    app = create_test_app()
    client = TestClient(app)

    with caplog.at_level(logging.INFO):
        response = client.get("/test")

    records = [
        record
        for record in caplog.records
        if record.message == "HTTP request completed"
    ]

    assert response.status_code == 200
    assert len(records) == 1

    record = records[0]

    assert record.method == "GET"
    assert record.path == "/test"
    assert record.status_code == 200
    assert record.duration_ms >= 0
    assert record.event == "http_request"


def test_middleware_logs_failed_request(caplog):
    app = create_test_app()

    @app.get("/error")
    def error_route():
        raise ValueError("Test exception")

    client = TestClient(app, raise_server_exceptions=False)

    with caplog.at_level(logging.ERROR):
        response = client.get("/error")

    records = [
        record for record in caplog.records if record.message == "HTTP request failed"
    ]

    assert response.status_code == 500
    assert len(records) == 1

    record = records[0]

    assert record.method == "GET"
    assert record.route == "/error"
    assert record.event == "unexpected_error"
    assert record.error_code == "INTERNAL_SERVER_ERROR"
    assert record.exc_info is None
    assert "Test exception" not in response.text
    assert response.headers["X-Request-ID"] == response.json()["request_id"]
    assert record.request_id == response.json()["request_id"]


def test_request_id_matches_response_header_and_json_log():
    app = create_test_app()
    client = TestClient(app)

    # cria um fluxo independente para capturar o JSON
    log_stream = io.StringIO()

    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("app.middleware.logging_middleware")

    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    try:
        response = client.get("/test")
    finally:
        logger.removeHandler(handler)
        handler.close()

    # pega o id da req
    response_request_id = response.headers["X-Request-ID"]

    # pega o json
    log_entries = [
        json.loads(line) for line in log_stream.getvalue().splitlines() if line.strip()
    ]

    request_logs = [
        log for log in log_entries if log.get("message") == "HTTP request completed"
    ]

    assert response.status_code == 200
    assert len(request_logs) == 1

    request_log = request_logs[0]

    # verifica log e resposta
    assert request_log["request_id"] == response_request_id
