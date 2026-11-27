import pytest
from unittest.mock import AsyncMock

from redis.exceptions import RedisError

from app.core.rate_limiter import RateLimiter


@pytest.fixture
def redis_mock():
    return AsyncMock()


@pytest.fixture
def rate_limiter(redis_mock):
    return RateLimiter(
        redis_client=redis_mock,
        max_requests=5,
        window_seconds=60
    )


@pytest.mark.asyncio
async def test_first_request_is_allowed(rate_limiter, redis_mock):
    redis_mock.eval.return_value = [1, 60]

    result = await rate_limiter.check("127.0.0.1")

    assert result.allowed is True
    assert result.limit == 5
    assert result.remaining == 4
    assert result.retry_after == 0
    assert result.reset_after == 60

    redis_mock.eval.assert_awaited_once()


@pytest.mark.asyncio
async def test_request_within_limit_is_allowed(rate_limiter, redis_mock):
    redis_mock.eval.return_value = [3, 45]

    result = await rate_limiter.check("127.0.0.1")

    assert result.allowed is True
    assert result.remaining == 2
    assert result.reset_after == 45


@pytest.mark.asyncio
async def test_request_at_limit_is_allowed(rate_limiter, redis_mock):
    redis_mock.eval.return_value = [5, 30]

    result = await rate_limiter.check("127.0.0.1")

    assert result.allowed is True
    assert result.remaining == 0


@pytest.mark.asyncio
async def test_request_exceeding_limit_is_blocked(rate_limiter, redis_mock):
    redis_mock.eval.return_value = [6, 25]

    result = await rate_limiter.check("127.0.0.1")

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after == 25
    assert result.reset_after == 25


@pytest.mark.asyncio
async def test_multiple_requests_exceeding_limit_are_blocked(
    rate_limiter,
    redis_mock
):
    redis_mock.eval.return_value = [10, 15]

    result = await rate_limiter.check("127.0.0.1")

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after == 15


@pytest.mark.asyncio
async def test_empty_identifier_raises_error(rate_limiter):
    with pytest.raises(ValueError):
        await rate_limiter.check("")


@pytest.mark.asyncio
async def test_redis_error_is_propagated(rate_limiter, redis_mock):
    redis_mock.eval.side_effect = RedisError("Redis unavailable")

    with pytest.raises(RedisError):
        await rate_limiter.check("127.0.0.1")


def test_zero_max_requests_raises_error(redis_mock):
    with pytest.raises(ValueError):
        RateLimiter(
            redis_client=redis_mock,
            max_requests=0,
            window_seconds=60
        )


def test_negative_max_requests_raises_error(redis_mock):
    with pytest.raises(ValueError):
        RateLimiter(
            redis_client=redis_mock,
            max_requests=-1,
            window_seconds=60
        )


def test_zero_window_raises_error(redis_mock):
    with pytest.raises(ValueError):
        RateLimiter(
            redis_client=redis_mock,
            max_requests=5,
            window_seconds=0
        )


def test_negative_window_raises_error(redis_mock):
    with pytest.raises(ValueError):
        RateLimiter(
            redis_client=redis_mock,
            max_requests=5,
            window_seconds=-1
        )