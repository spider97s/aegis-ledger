from app.exceptions.base import (
    ApplicationError,
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    InfrastructureError,
    NotFoundError,
)
from app.exceptions.infrastructure import DependencyUnavailableError
from app.exceptions.rate_limit import RateLimitExceededError

ERROR_STATUS: dict[type[ApplicationError], int] = {
    AuthenticationError: 401,
    AuthorizationError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    BusinessRuleError: 422,
    RateLimitExceededError: 429,
    DependencyUnavailableError: 503,
    InfrastructureError: 500,
    ApplicationError: 500,
}


def status_for_error(exc: ApplicationError) -> int:
    for cls in type(exc).__mro__:
        if cls in ERROR_STATUS:
            return ERROR_STATUS[cls]
    return 500
