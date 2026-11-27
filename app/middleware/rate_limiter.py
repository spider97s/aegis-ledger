import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from redis.exceptions import RedisError

from app.config.settings import settings
from app.core.rate_limiter import RateLimiter
from app.core.redis import create_redis_client

logger = logging.getLogger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):

        super().__init__(app)

        self.rate_limiter = RateLimiter(
            redis_client=create_redis_client(),
            max_requests=settings.RATE_LIMIT_REQUESTS,
            window_seconds=settings.RATE_LIMIT_WINDOW
        )

    async def dispatch(self, request: Request, call_next):

        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)
        
        rate_limiter = getattr(
        request.app.state,
        "rate_limiter",
        None
    )

        if rate_limiter is None:
            logger.error("Rate limiter não foi inicializado.")

            return JSONResponse(
                status_code=503,
                content={"detail": "Serviço temporariamente indisponível."}
            )

        client_ip = request.client.host if request.client else "unknown"

        try:
            result = await request.app.state.rate_limiter.check(client_ip)

        except RedisError:

            logger.exception(
                "Redis unavailable during rate limit verification",
                extra={
                    "event": "rate_limit_redis_error",
                    "client_ip": client_ip,
                    "path": request.url.path,
                    "method": request.method
                }
            )

            if settings.RATE_LIMIT_FAIL_OPEN:
                return await call_next(request)

            return JSONResponse(
                status_code=503,
                content={
                    "detail": "Serviço temporariamente indisponível."
                },
                headers={
                    "Retry-After": "5"
                }
            )

        headers = {
            "X-RateLimit-Limit": str(result.limit),
            "X-RateLimit-Remaining": str(result.remaining),
            "X-RateLimit-Reset": str(result.reset_after)
        }

        if not result.allowed:

            headers["Retry-After"] = str(result.retry_after)

            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Limite de requisições excedido.",
                    "retry_after": result.retry_after
                },
                headers=headers
            )

        response = await call_next(request)

        response.headers.update(headers)

        return response