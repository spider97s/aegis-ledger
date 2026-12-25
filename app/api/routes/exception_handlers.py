import logging
import traceback
from collections.abc import Mapping
from datetime import UTC, datetime
from http import HTTPStatus
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes.error_mapping import status_for_error
from app.exceptions.base import ApplicationError
from app.exceptions.idempotency import IdempotencyStateError
from app.exceptions.rate_limit import RateLimitExceededError
from app.schemas.error import ProblemDetails, ValidationIssue

logger = logging.getLogger(__name__)
PROBLEM_MEDIA_TYPE = "application/problem+json"


def get_request_id(request: Request) -> UUID:
    existing = getattr(request.state, "request_id", None)
    try:
        request_id = UUID(str(existing))
    except (ValueError, TypeError, AttributeError):
        request_id = uuid4()
    request.state.request_id = str(request_id)
    return request_id


def _title_for_status(status: int) -> str:
    if status == 422:
        return "Unprocessable Content"
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return "Request Error"


def _safe_server_detail(status: int) -> str:
    if status == 503:
        return "Serviço temporariamente indisponível."
    return "Erro interno do servidor."


def _headers(
    request_id: UUID, status: int, headers: Mapping[str, str] | None = None
) -> dict[str, str]:
    # O novo body não pode reaproveitar content-type/content-length antigos.
    result = {
        key.lower(): value
        for key, value in (headers or {}).items()
        if key.lower() not in {"content-type", "content-length", "x-request-id"}
    }
    result["x-request-id"] = str(request_id)
    if status == 401:
        result.setdefault("www-authenticate", "Bearer")
    return result


def problem_response(
    request: Request,
    *,
    status: int,
    code: str,
    detail: str,
    headers: Mapping[str, str] | None = None,
    errors: list[ValidationIssue] | None = None,
    retry_after: int | None = None,
) -> Response:
    # Construtor compartilhado para handlers e middlewares.
    request_id = get_request_id(request)
    response_headers = _headers(request_id, status, headers)
    if status < 200 or status in {204, 205, 304}:
        return Response(status_code=status, headers=response_headers)

    problem = ProblemDetails(
        type=f"urn:sistemabanco:problem:{code.lower().replace('_', '-')}",
        title=_title_for_status(status),
        status=status,
        detail=_safe_server_detail(status) if status >= 500 else detail,
        instance=f"urn:uuid:{request_id}",
        code=code,
        request_id=request_id,
        timestamp=datetime.now(UTC),
        errors=errors,
        retry_after=retry_after,
    )
    return JSONResponse(
        status_code=status,
        content=problem.model_dump(mode="json", exclude_none=True),
        headers=response_headers,
        media_type=PROBLEM_MEDIA_TYPE,
    )


def _log_error(
    request: Request, *, exc: Exception, status: int, code: str, event: str
) -> None:
    request_id = get_request_id(request)
    route = request.scope.get("route")
    fields = {
        "event": event,
        "request_id": str(request_id),
        "error_type": type(exc).__name__,
        "error_code": code,
        "status_code": status,
        "method": request.method,
        "route": getattr(route, "path", None),
    }
    if status >= 500:
        if isinstance(exc, IdempotencyStateError):
            reason = exc.details.get("reason")
            if isinstance(reason, str) and reason in {
                "missing_record",
                "missing_completed_at",
                "missing_response_body",
                "missing_status_code",
                "invalid_status_code",
                "invalid_response_body",
            }:
                fields["error_reason"] = reason
        fields["error_frames"] = [
            {
                "file": Path(frame.filename).name,
                "function": frame.name,
                "line": frame.lineno,
            }
            for frame in traceback.extract_tb(exc.__traceback__)
        ]
        if exc.__cause__ is not None:
            fields["error_cause_type"] = type(exc.__cause__).__name__
        level = logging.ERROR
    elif status in {403, 429}:
        level = logging.WARNING
    else:
        level = logging.INFO
    logger.log(level, "HTTP request failed", extra=fields)


def application_error_response(
    request: Request,
    exc: ApplicationError,
    *,
    headers: Mapping[str, str] | None = None,
) -> Response:
    status = status_for_error(exc)
    response_headers = dict(headers or {})
    retry_after = None
    if isinstance(exc, RateLimitExceededError) and exc.retry_after is not None:
        retry_after = exc.retry_after
        response_headers["Retry-After"] = str(retry_after)
    _log_error(
        request, exc=exc, status=status, code=exc.code, event="application_error"
    )
    return problem_response(
        request,
        status=status,
        code=exc.code,
        detail=exc.message,
        headers=response_headers,
        retry_after=retry_after,
    )


async def application_error_handler(
    request: Request, exc: ApplicationError
) -> Response:
    return application_error_response(request, exc)


def _validation_message(code: str) -> str:
    messages = {
        "missing": "Campo obrigatório.",
        "uuid_parsing": "UUID inválido.",
        "uuid_type": "UUID inválido.",
        "int_parsing": "Número inteiro inválido.",
        "decimal_parsing": "Número decimal inválido.",
        "greater_than": "Valor abaixo do limite permitido.",
        "string_too_short": "Texto menor que o tamanho permitido.",
        "string_too_long": "Texto maior que o tamanho permitido.",
        "json_invalid": "JSON inválido.",
    }
    return messages.get(code, "Valor inválido.")


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> Response:
    errors: list[ValidationIssue] = []
    for item in exc.errors():
        code = str(item.get("type", "invalid"))
        location = [
            part if isinstance(part, int) else str(part)[:100]
            for part in item.get("loc", ())[:12]
        ]
        errors.append(
            ValidationIssue(
                location=location, code=code, message=_validation_message(code)
            )
        )
    _log_error(
        request,
        exc=exc,
        status=422,
        code="REQUEST_VALIDATION_ERROR",
        event="request_validation_error",
    )
    return problem_response(
        request,
        status=422,
        code="REQUEST_VALIDATION_ERROR",
        detail="A requisição contém dados inválidos.",
        errors=errors,
    )


async def http_error_handler(request: Request, exc: StarletteHTTPException) -> Response:
    detail = (
        exc.detail
        if isinstance(exc.detail, str)
        else _title_for_status(exc.status_code)
    )
    code = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "UNPROCESSABLE_CONTENT",
        429: "TOO_MANY_REQUESTS",
        500: "INTERNAL_SERVER_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }.get(exc.status_code, f"HTTP_{exc.status_code}")
    _log_error(request, exc=exc, status=exc.status_code, code=code, event="http_error")
    return problem_response(
        request, status=exc.status_code, code=code, detail=detail, headers=exc.headers
    )


async def database_error_handler(request: Request, exc: Exception) -> Response:
    from app.core.database_errors import translate_database_error

    translated = translate_database_error(exc)
    status = status_for_error(translated)
    _log_error(
        request, exc=exc, status=status, code=translated.code, event="database_error"
    )
    return problem_response(
        request, status=status, code=translated.code, detail=translated.message
    )


async def unexpected_error_handler(request: Request, exc: Exception) -> Response:
    _log_error(
        request,
        exc=exc,
        status=500,
        code="INTERNAL_SERVER_ERROR",
        event="unexpected_error",
    )
    return problem_response(
        request, status=500, code="INTERNAL_SERVER_ERROR", detail=""
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApplicationError, application_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    try:
        from sqlalchemy.exc import SQLAlchemyError
    except ModuleNotFoundError as exc:
        if exc.name != "sqlalchemy":
            raise
    else:
        app.add_exception_handler(SQLAlchemyError, database_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
