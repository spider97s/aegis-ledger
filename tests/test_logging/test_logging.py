import json
import logging

from app.core.logging_config import JsonFormatter, request_id_var


def create_log_record(message="Test message", level=logging.INFO, **extra):
    record = logging.LogRecord(
        name="test_logger",
        level=level,
        pathname="test_logging.py",
        lineno=10,
        msg=message,
        args=(),
        exc_info=None
    )

    for key, value in extra.items():
        setattr(record, key, value)

    return record


def test_json_formatter_returns_valid_json():
    formatter = JsonFormatter()
    record = create_log_record()

    result = formatter.format(record)
    data = json.loads(result)

    assert isinstance(data, dict)
    assert data["message"] == "Test message"


def test_json_formatter_includes_basic_fields():
    formatter = JsonFormatter()
    record = create_log_record()

    data = json.loads(formatter.format(record))

    assert data["level"] == "INFO"
    assert data["logger"] == "test_logger"
    assert "timestamp" in data


def test_json_formatter_includes_request_id():
    formatter = JsonFormatter()
    record = create_log_record()

    token = request_id_var.set("request-123")

    try:
        data = json.loads(formatter.format(record))
    finally:
        request_id_var.reset(token)

    assert data["request_id"] == "request-123"


def test_json_formatter_includes_allowed_extra_fields():
    formatter = JsonFormatter()

    record = create_log_record(
        method="POST",
        path="/transaction/deposit",
        status_code=201,
        duration_ms=12.5,
        event="http_request",
        user_id="user-123",
        transaction_type="DEPOSIT"
    )

    data = json.loads(formatter.format(record))

    assert data["method"] == "POST"
    assert data["path"] == "/transaction/deposit"
    assert data["status_code"] == 201
    assert data["duration_ms"] == 12.5
    assert data["event"] == "http_request"
    assert data["user_id"] == "user-123"
    assert data["transaction_type"] == "DEPOSIT"


def test_json_formatter_ignores_unsupported_extra_fields():
    formatter = JsonFormatter()

    record = create_log_record(
        password="secret",
        cpf="529.982.247-25"
    )

    data = json.loads(formatter.format(record))

    assert "password" not in data
    assert "cpf" not in data


def test_json_formatter_includes_exception():
    formatter = JsonFormatter()

    try:
        raise ValueError("Invalid value")
    except ValueError:
        record = logging.LogRecord(
            name="test_logger",
            level=logging.ERROR,
            pathname="test_logging.py",
            lineno=50,
            msg="An error occurred",
            args=(),
            exc_info=__import__("sys").exc_info()
        )

    data = json.loads(formatter.format(record))

    assert "exception" in data
    assert "ValueError" in data["exception"]
    assert "Invalid value" in data["exception"]
