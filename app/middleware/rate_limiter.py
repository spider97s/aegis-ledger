import logging

from fastapi import Request
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routes.exception_handlers import application_error_response
from app.config.settings import settings
from app.exceptions.rate_limit import (
    RateLimitExceededError,
    RateLimiterUnavailableError,
)

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        rate_limiter = getattr(request.app.state, "rate_limiter", None)

        if rate_limiter is None:
            # Preserva a política anterior: configuração ausente sempre é 503.
            return application_error_response(request, RateLimiterUnavailableError())

        client_ip = request.client.host if request.client else "unknown"

        try:
            result = await rate_limiter.check(client_ip)
        except RedisError as exc:
            if settings.RATE_LIMIT_FAIL_OPEN:
                # Não registre a mensagem do driver: pode conter conexão/credenciais.
                logger.warning(
                    "Redis unavailable during rate limit verification",
                    extra={
                        "event": "rate_limit_redis_error",
                        "error_type": type(exc).__name__,
                        "method": request.method,
                    },
                )
                return await call_next(request)

            return application_error_response(
                request,
                RateLimiterUnavailableError(),
                headers={"Retry-After": "5"},
            )

        headers = {
            "X-RateLimit-Limit": str(result.limit),
            "X-RateLimit-Remaining": str(result.remaining),
            "X-RateLimit-Reset": str(result.reset_after),
        }

        if not result.allowed:
            return application_error_response(
                request,
                RateLimitExceededError(retry_after=result.retry_after),
                headers=headers,
            )

        response = await call_next(request)
        response.headers.update(headers)
        return response
