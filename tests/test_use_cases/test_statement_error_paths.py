from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.exceptions.statement import InvalidStatementPeriodError
from app.repository.accounts import AccountRepository
from app.repository.statement import StatementRepository
from app.use_cases.statement import StatementUseCase


@pytest.mark.parametrize("timezone_first", [True, False])
def test_statement_rejects_mixed_timezone_datetimes(timezone_first):
    account_id = uuid4()
    user_id = uuid4()

    account_repository = Mock(spec=AccountRepository)
    account_repository.get_by_id.return_value = SimpleNamespace(
        id=account_id,
        user_id=user_id,
        balance=Decimal("100.00"),
    )
    statement_repository = Mock(spec=StatementRepository)

    use_case = StatementUseCase(
        account_repository=account_repository,
        statment_repository=statement_repository,
    )
    start_date = datetime(2026, 1, 1, tzinfo=UTC if timezone_first else None)
    end_date = datetime(2026, 1, 2, tzinfo=None if timezone_first else UTC)

    with pytest.raises(InvalidStatementPeriodError) as exc:
        use_case.get_statment(
            account_id=account_id,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
        )

    assert exc.value.code == "INVALID_STATEMENT_PERIOD"
    assert isinstance(exc.value.__cause__, TypeError)
    account_repository.get_by_id.assert_called_once_with(account_id)
    statement_repository.get_account_transactions.assert_not_called()
