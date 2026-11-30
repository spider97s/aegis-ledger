from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config.settings import settings
from app.core.rate_limiter import RateLimiter
from app.core.redis import create_redis_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = create_redis_client()

    app.state.redis = redis_client

    app.state.rate_limiter = RateLimiter(
        redis_client=redis_client,
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW,
    )

    try:
        yield

    finally:
        await app.state.redis.aclose()
