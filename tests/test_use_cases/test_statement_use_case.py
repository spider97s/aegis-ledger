import uuid
from unittest.mock import Mock

import pytest

from app.exceptions.account import AccountNotFoundError
from app.repository.accounts import AccountRepository
from app.repository.transaction import TransactionRepository
from app.schemas.transaction import Transaction
from app.types.transactionType import TransactionType
from app.use_cases.statement import StatementRepository, StatementUseCase


def test_get_statement(db_session, account_on_db, another_account_on_db):
    transaction_rep = TransactionRepository(db_session=db_session)

    trans = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.DEPOSIT,
        amount=100,
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id,
    )

    transaction_rep.deposit(transaction=trans)

    use_case = StatementUseCase(
        account_repository=AccountRepository(db_session=db_session),
        statment_repository=StatementRepository(db_session=db_session),
    )

    statement = use_case.get_statment(
        account_id=account_on_db.id, user_id=account_on_db.user_id
    )

    assert statement is not None
    assert statement.account_id == account_on_db.id
    assert statement.current_balance == account_on_db.balance


def test_get_statement_invalid_id(db_session):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)

    with pytest.raises(AccountNotFoundError):
        uc.get_statment(account_id=uuid.uuid4(), user_id=uuid.uuid4())


def test_get_statement_account_not_found(monkeypatch):

    account_repository = Mock()
    statement_repository = Mock()

    account_repository.get_by_id.return_value = (
        None  # simulando o comportamento do repository
    )

    use_case = StatementUseCase(
        account_repository=account_repository, statment_repository=statement_repository
    )

    with pytest.raises(AccountNotFoundError) as exc:
        use_case.get_statment(  # corrigir erros de escrita dps
            account_id=uuid.uuid4(), user_id=uuid.uuid4()
        )

    assert exc.value.code == "ACCOUNT_NOT_FOUND"

    account_repository.get_by_id.assert_called_once()
    statement_repository.get_account_transactions.assert_not_called()
