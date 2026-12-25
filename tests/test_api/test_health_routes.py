import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from redis.exceptions import RedisError

from app.api.routes.deps import get_db_session
from app.api.routes.health_routes import check_db, check_redis

# Testes unitários - DB


@pytest.mark.asyncio
async def test_check_db_healthy():
    session = MagicMock()

    result = await check_db(session)

    assert result["status"] == "healthy"
    assert "latency_ms" in result
    session.execute.assert_called_once()


@pytest.mark.asyncio
async def test_check_db_unhealthy():
    session = MagicMock()
    session.execute.side_effect = Exception("Database unavailable")

    result = await check_db(session)

    assert result["status"] == "unhealthy"
    assert result["error"] == "Não foi possível comunicar com o banco de dados."
    assert "Database unavailable" not in str(result)
    assert "latency_ms" in result


# Testes unitários - redis


@pytest.mark.asyncio
async def test_check_redis_healthy():
    redis_client = MagicMock()
    redis_client.ping = AsyncMock(return_value=True)

    result = await check_redis(redis_client)

    assert result["status"] == "healthy"
    assert "latency_ms" in result
    redis_client.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_redis_invalid_response():
    redis_client = MagicMock()
    redis_client.ping = AsyncMock(return_value=False)

    result = await check_redis(redis_client)

    assert result["status"] == "unhealthy"
    assert result["message"] == "redis não respondeu corretamente ao Ping."


@pytest.mark.asyncio
async def test_check_redis_timeout():
    redis_client = MagicMock()
    redis_client.ping = AsyncMock()

    async def fake_wait_for(coroutine, timeout):
        coroutine.close()
        raise asyncio.TimeoutError

    with patch(
        "app.api.routes.health_routes.asyncio.wait_for",
        new=fake_wait_for,
    ):
        result = await check_redis(redis_client)

    assert result["status"] == "unhealthy"
    assert result["message"] == "Timeout ao conectar com Redis."


@pytest.mark.asyncio
async def test_check_redis_connection_error():
    redis_client = MagicMock()
    redis_client.ping = AsyncMock(side_effect=RedisError())

    result = await check_redis(redis_client)

    assert result["status"] == "unhealthy"
    assert result["message"] == "Não foi possível comunicar com Redis."


@pytest.mark.asyncio
async def test_check_redis_unexpected_error():
    redis_client = MagicMock()
    redis_client.ping = AsyncMock(side_effect=ValueError())

    result = await check_redis(redis_client)

    assert result["status"] == "unhealthy"
    assert result["message"] == "Erro inesperado ao verificar Redis."


# Testes de integração - Health endpoints


def test_health_check(client):
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_health_check_detailed_healthy(client):
    db_session = MagicMock()

    application = client.app
    application.dependency_overrides[get_db_session] = lambda: db_session

    try:
        with (
            patch(
                "app.api.routes.health_routes.check_db",
                new_callable=AsyncMock,
                return_value={"status": "healthy", "latency_ms": 1.0},
            ),
            patch(
                "app.api.routes.health_routes.check_redis",
                new_callable=AsyncMock,
                return_value={"status": "healthy", "latency_ms": 1.0},
            ),
        ):
            response = client.get("/health/detailed")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["checks"]["database"]["status"] == "healthy"
        assert response.json()["checks"]["redis"]["status"] == "healthy"

    finally:
        application.dependency_overrides.clear()


def test_health_check_detailed_unhealthy(client):
    db_session = MagicMock()

    application = client.app
    application.dependency_overrides[get_db_session] = lambda: db_session

    async def fake_check_db(session):
        return {
            "status": "unhealthy",
            "error": "Database unavailable",
        }

    async def fake_check_redis(redis_client):
        return {
            "status": "healthy",
            "latency_ms": 1.0,
        }

    try:
        with (
            patch(
                "app.api.routes.health_routes.check_db",
                side_effect=fake_check_db,
            ),
            patch(
                "app.api.routes.health_routes.check_redis",
                side_effect=fake_check_redis,
            ),
        ):
            response = client.get("/health/detailed")

        assert response.status_code == 503
        assert response.json()["status"] == "unhealthy"
        assert response.json()["checks"]["database"]["status"] == "unhealthy"
        assert response.json()["checks"]["redis"]["status"] == "healthy"

    finally:
        application.dependency_overrides.clear()
