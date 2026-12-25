import logging
import time
import uuid

from fastapi import Request

from app.api.routes.exception_handlers import (
    application_error_response,
    unexpected_error_handler,
)
from app.core.logging_config import request_id_var
from app.exceptions.base import ApplicationError

logger = logging.getLogger(__name__)


async def logging_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    token = request_id_var.set(request_id)
    start_time = time.perf_counter()

    try:
        try:
            response = await call_next(request)
        except ApplicationError as exc:
            # Fallback para exceções de outros middlewares, fora do
            # ExceptionMiddleware do Starlette.
            response = application_error_response(request, exc)
        except Exception as exc:
            # Um único evento de falha, sem exc_info/payload bruto.
            # Também impede que o servidor serialize a mensagem original.
            response = await unexpected_error_handler(request, exc)

        duration = (time.perf_counter() - start_time) * 1000
        route = request.scope.get("route")
        logger.info(
            "HTTP request completed",
            extra={
                "method": request.method,
                "path": getattr(route, "path", "<unmatched>"),
                "status_code": response.status_code,
                "duration_ms": round(duration, 2),
                "event": "http_request",
            },
        )

        response.headers["X-Request-ID"] = request_id
        return response

    finally:
        request_id_var.reset(token)
