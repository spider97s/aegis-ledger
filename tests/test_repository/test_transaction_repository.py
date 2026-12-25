import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.db.models import Transaction as TransactionModel
from app.exceptions.account import AccountNotFoundError
from app.exceptions.transaction import SourceAccountNotFoundError
from app.repository.transaction import TransactionRepository
from app.schemas.transaction import Transaction
from app.types.transactionType import TransactionType


def test_transaction_repository_transfer_acc_not_found(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.TRANSFER,
        amount=Decimal("300.00"),
        source_account_id=uuid.uuid4(),
        destination_account_id=account_on_db.id,
    )

    with pytest.raises(SourceAccountNotFoundError) as exc:
        rep.transfer(transaction=transaction)

    assert exc.value.code == "SOURCE_ACCOUNT_NOT_FOUND"
    db_session.rollback()


def test_transaction_schema_deposit_invalid_amount(account_on_db):
    # O schema valida o valor antes de o repository receber a transação.
    with pytest.raises(ValidationError) as exc:
        Transaction(
            id=uuid.uuid4(),
            type=TransactionType.DEPOSIT,
            amount=Decimal("-1"),
            source_account_id=account_on_db.id,
            destination_account_id=None,
        )

    assert exc.value.errors()[0]["loc"] == ("amount",)


def test_transaction_repository_deposit_account_not_found(db_session):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.DEPOSIT,
        amount=Decimal("100.00"),
        source_account_id=uuid.uuid4(),
        destination_account_id=None,
    )

    with pytest.raises(AccountNotFoundError) as exc:
        rep.deposit(transaction=transaction)

    assert exc.value.code == "ACCOUNT_NOT_FOUND"
    db_session.rollback()


def test_transaction_schema_withdraw_invalid_amount(account_on_db):
    with pytest.raises(ValidationError) as exc:
        Transaction(
            id=uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=Decimal("0"),
            source_account_id=account_on_db.id,
            destination_account_id=None,
        )

    assert exc.value.errors()[0]["loc"] == ("amount",)


def test_transaction_repository_withdraw_account_not_found(db_session):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.WITHDRAW,
        amount=Decimal("100.00"),
        source_account_id=uuid.uuid4(),
        destination_account_id=None,
    )

    with pytest.raises(AccountNotFoundError) as exc:
        rep.withdraw(transaction=transaction)

    assert exc.value.code == "ACCOUNT_NOT_FOUND"
    db_session.rollback()


def test_transaction_repository_deposit_does_not_commit(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)
    initial_balance = account_on_db.balance
    transaction_id = uuid.uuid4()

    transaction = Transaction(
        id=transaction_id,
        type=TransactionType.DEPOSIT,
        amount=Decimal("100.00"),
        source_account_id=account_on_db.id,
        destination_account_id=None,
    )

    try:
        result = rep.deposit(transaction=transaction)
        assert result.id == transaction_id
        assert account_on_db.balance == initial_balance + Decimal("100.00")
        assert db_session.get(TransactionModel, transaction_id) is not None
    finally:
        # O repository deve ter feito apenas flush, sem commit.
        db_session.rollback()

    db_session.refresh(account_on_db)
    assert account_on_db.balance == initial_balance
    assert db_session.get(TransactionModel, transaction_id) is None
