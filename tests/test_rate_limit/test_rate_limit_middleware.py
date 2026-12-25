import logging
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import RedisError
from redis.exceptions import TimeoutError as RedisTimeoutError

from app.config.settings import settings
from app.core.rate_limiter import RateLimiter
from app.middleware.rate_limiter import RateLimitMiddleware


@pytest.fixture
def app():
    app = FastAPI()

    redis_mock = AsyncMock()

    app.state.rate_limiter = RateLimiter(
        redis_client=redis_mock, max_requests=100, window_seconds=60
    )

    app.add_middleware(RateLimitMiddleware)

    @app.get("/test")
    async def test_route():
        return {"message": "success"}

    return app


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


def mock_result(allowed=True, limit=100, remaining=99, retry_after=0, reset_after=60):
    return type(
        "Result",
        (),
        {
            "allowed": allowed,
            "limit": limit,
            "remaining": remaining,
            "retry_after": retry_after,
            "reset_after": reset_after,
        },
    )()


def test_request_allowed(client):
    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_result()

        response = client.get("/test")

    assert response.status_code == 200
    assert response.json() == {"message": "success"}

    assert response.headers["X-RateLimit-Limit"] == "100"
    assert response.headers["X-RateLimit-Remaining"] == "99"
    assert response.headers["X-RateLimit-Reset"] == "60"


def test_request_blocked(client):
    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_result(
            allowed=False, remaining=0, retry_after=30, reset_after=30
        )

        response = client.get("/test")

    assert response.status_code == 429
    assert response.json()["detail"] == ("Limite de requisições excedido.")

    assert response.json()["retry_after"] == 30
    assert response.json()["code"] == "RATE_LIMIT_EXCEEDED"
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["X-Request-ID"] == response.json()["request_id"]
    assert response.headers["Retry-After"] == "30"
    assert response.headers["X-RateLimit-Remaining"] == "0"


def test_redis_error_fail_closed(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_FAIL_OPEN", False)

    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        mock_check.side_effect = RedisError("Redis unavailable")

        response = client.get("/test")

    assert response.status_code == 503
    assert response.json()["detail"] == ("Serviço temporariamente indisponível.")

    assert response.json()["code"] == "RATE_LIMITER_UNAVAILABLE"
    assert response.headers["Retry-After"] == "5"


def test_redis_error_fail_open(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_FAIL_OPEN", True)

    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        mock_check.side_effect = RedisError("Redis unavailable")

        response = client.get("/test")

    assert response.status_code == 200
    assert response.json() == {"message": "success"}


def test_rate_limit_disabled(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", False)

    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        response = client.get("/test")

    assert response.status_code == 200
    mock_check.assert_not_awaited()


@pytest.mark.parametrize(
    "redis_exception",
    [
        RedisError("Redis error"),
        RedisConnectionError("Connection refused"),
        RedisTimeoutError("Connection timeout"),
    ],
)
def test_redis_failures_return_503(client, monkeypatch, redis_exception):
    monkeypatch.setattr(settings, "RATE_LIMIT_FAIL_OPEN", False)

    with patch.object(RateLimiter, "check", new_callable=AsyncMock) as mock_check:
        mock_check.side_effect = redis_exception

        response = client.get("/test")

    assert response.status_code == 503


def test_rate_limit_middleware_without_rate_limiter(monkeypatch, caplog):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"message": "success"}

    with caplog.at_level(logging.ERROR, logger="app.api.routes.exception_handlers"):
        response = TestClient(app).get("/test")

    assert response.status_code == 503

    assert response.json()["detail"] == "Serviço temporariamente indisponível."
    assert response.json()["code"] == "RATE_LIMITER_UNAVAILABLE"
    assert response.headers["content-type"].startswith("application/problem+json")
    assert any(
        getattr(record, "error_code", None) == "RATE_LIMITER_UNAVAILABLE"
        for record in caplog.records
    )
