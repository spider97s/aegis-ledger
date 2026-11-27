from fastapi import FastAPI

from contextlib import asynccontextmanager

from app.api.routes.user_routes import router as router_user
from app.api.routes.accounts_routes import router as router_account
from app.api.routes.transaction_routes import router as router_transaction
from app.api.routes.statement_routes import router as router_statement
from app.api.routes.health_routes import router as router_health

from app.config.settings import settings
from app.core.logging_config import setup_logging
from app.middleware.logging_middleware import logging_middleware
from app.middleware.rate_limiter import RateLimitMiddleware
from app.core.rate_limiter import RateLimiter

from app.core.redis import create_redis_client

setup_logging()

@asynccontextmanager
async def lifespan(app : FastAPI):
    redis_client = create_redis_client()

    app.state.redis = redis_client

    app.state.rate_limiter = RateLimiter(
        redis_client=redis_client,
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW
    )

    try:
        yield 

    finally:
        await app.state.redis.aclose()

app = FastAPI(
    title="API SistemaBanco",
    version="1.0.7",
    debug=settings.DEBUG,
    lifespan=lifespan
)

app.include_router(router_user)
app.include_router(router_account)
app.include_router(router_transaction)
app.include_router(router_statement)
app.include_router(router_health)

app.middleware("http")(logging_middleware)
app.add_middleware(RateLimitMiddleware)