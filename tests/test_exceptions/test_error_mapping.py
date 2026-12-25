import unittest

from app.api.routes.error_mapping import status_for_error
from app.exceptions.account import (
    AccountAlreadyExistsError,
    AccountHasBalanceError,
    AccountNotFoundError,
    AccountOwnershipError,
)
from app.exceptions.auth import InsufficientPermissionsError, InvalidCredentialsError
from app.exceptions.base import ApplicationError, BusinessRuleError
from app.exceptions.idempotency import IdempotencyConflictError, IdempotencyStateError
from app.exceptions.infrastructure import (
    DataIntegrityError,
    DatabaseError,
    DatabaseTimeoutError,
    DatabaseUnavailableError,
    RedisUnavailableError,
)
from app.exceptions.rate_limit import (
    RateLimitExceededError,
    RateLimiterUnavailableError,
)
from app.exceptions.statement import (
    InvalidStatementPeriodError,
    StatementTransactionsNotFoundError,
)
from app.exceptions.transaction import (
    DestinationAccountNotFoundError,
    InsufficientBalanceError,
)
from app.exceptions.user import (
    CPFAlreadyRegisteredError,
    UserHasActiveAccountsError,
    UserOwnershipError,
)


class TestErrorMapping(unittest.TestCase):
    def test_statuses(self):
        cases = [
            (ApplicationError, 500),
            (AccountNotFoundError, 404),
            (DestinationAccountNotFoundError, 404),
            (AccountOwnershipError, 403),
            (AccountAlreadyExistsError, 409),
            (AccountHasBalanceError, 409),
            (UserHasActiveAccountsError, 409),
            (UserOwnershipError, 403),
            (InsufficientPermissionsError, 403),
            (InvalidStatementPeriodError, 422),
            (StatementTransactionsNotFoundError, 404),
            (InvalidCredentialsError, 401),
            (CPFAlreadyRegisteredError, 409),
            (InsufficientBalanceError, 422),
            (RateLimitExceededError, 429),
            (RateLimiterUnavailableError, 503),
            (IdempotencyConflictError, 409),
            (IdempotencyStateError, 500),
            (DataIntegrityError, 500),
            (DatabaseError, 500),
            (DatabaseUnavailableError, 503),
            (DatabaseTimeoutError, 503),
            (RedisUnavailableError, 503),
        ]
        for cls, status in cases:
            with self.subTest(cls=cls.__name__):
                self.assertEqual(status_for_error(cls()), status)

    def test_inheritance_and_exception_state(self):
        exc = InsufficientBalanceError(details={"balance": 100})
        self.assertIsInstance(exc, BusinessRuleError)
        self.assertIsInstance(exc, ApplicationError)
        self.assertEqual(str(exc), "Saldo indisponível")
        self.assertEqual(exc.code, "INSUFFICIENT_BALANCE")
        self.assertEqual(exc.details, {"balance": 100})
        self.assertEqual(InsufficientBalanceError().details, {})

    def test_invalid_retry_after(self):
        for value in (-1, True, 1.2, "3"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    RateLimitExceededError(retry_after=value)
