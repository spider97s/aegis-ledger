from unittest.mock import MagicMock

import redis.asyncio as redis

from app.config.settings import settings
from app.core.redis import create_redis_client


def test_create_redis_client(monkeypatch):
    mock_from_url = MagicMock()
    monkeypatch.setattr(redis, "from_url", mock_from_url)

    create_redis_client()

    mock_from_url.assert_called_once_with(
        settings.REDIS_URL,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )
