from app.exceptions.base import DomainError
from app.exceptions.infrastructure import DependencyUnavailableError


class RateLimitExceededError(DomainError):
    code = "RATE_LIMIT_EXCEEDED"
    default_message = "Limite de requisições excedido."

    def __init__(
        self, message: str | None = None, *, retry_after: int | None = None
    ) -> None:
        super().__init__(message)
        if retry_after is not None and (
            isinstance(retry_after, bool)
            or not isinstance(retry_after, int)
            or retry_after < 0
        ):
            raise ValueError("retry_after deve ser um inteiro não negativo")
        self.retry_after = retry_after


class RateLimiterUnavailableError(DependencyUnavailableError):
    code = "RATE_LIMITER_UNAVAILABLE"
