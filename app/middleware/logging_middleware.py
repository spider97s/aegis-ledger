import logging
import time
import uuid

from fastapi import Request

from app.core.logging_config import request_id_var

logger = logging.getLogger(__name__)


async def logging_middleware(request: Request, call_next):

    request_id = str(uuid.uuid4())
    token = request_id_var.set(request_id)

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration = (time.perf_counter() - start_time) * 1000

        logger.info(
            "HTTP request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration, 2),
                "event": "http_request",
            },
        )

        response.headers["X-Request-ID"] = request_id

        return response

    except Exception:
        logger.exception(
            "HTTP request failed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "event": "http_request_failed",
            },
        )

        raise

    finally:
        request_id_var.reset(token)
