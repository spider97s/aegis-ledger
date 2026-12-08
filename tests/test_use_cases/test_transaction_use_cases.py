import uuid

import pytest
from fastapi import HTTPException, status
from pydantic import ValidationError

from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.repository.transaction import TransactionRepository
from app.use_cases.transaction import TransactionUseCase


def test_transaction_transfer(db_session, account_on_db, account_on_db_different_user):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    uc.transfer(
        source_account_id=account_on_db.id,
        destination_account_id=account_on_db_different_user.id,
        amount=300,
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )

    transfer_on_db = db_session.query(TransactionModel).first()

    source_account = (
        db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
    )
    destination_account = (
        db_session.query(AccountModel)
        .filter_by(id=account_on_db_different_user.id)
        .first()
    )

    assert transfer_on_db is not None
    assert transfer_on_db.source_account == account_on_db
    assert transfer_on_db.destination_account == account_on_db_different_user
    assert transfer_on_db.amount == 300
    assert transfer_on_db.source_account.name == source_account.name
    assert transfer_on_db.destination_account.name == destination_account.name

    assert source_account.balance == 0
    assert source_account.id == transfer_on_db.source_account_id
    assert destination_account.balance == 600
    assert destination_account.id == transfer_on_db.destination_account_id


def test_transaction_transfer_same_user_dif_accounts(
    db_session, account_on_db, another_account_on_db
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    uc.transfer(
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id,
        amount=300,
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )

    transfer_on_db = db_session.query(TransactionModel).first()

    source_account = (
        db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
    )
    destination_account = (
        db_session.query(AccountModel).filter_by(id=another_account_on_db.id).first()
    )

    assert transfer_on_db is not None
    assert transfer_on_db.source_account == account_on_db
    assert transfer_on_db.destination_account == another_account_on_db
    assert transfer_on_db.amount == 300

    assert source_account.balance == 0
    assert source_account.id == transfer_on_db.source_account_id
    assert destination_account.balance == 600
    assert destination_account.id == transfer_on_db.destination_account_id


def test_transaction_transfer_invalid_amount(
    db_session, account_on_db, account_on_db_different_user
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    with pytest.raises(ValidationError):
        uc.transfer(
            source_account_id=account_on_db.id,
            destination_account_id=account_on_db_different_user.id,
            amount=-300,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )

    with pytest.raises(HTTPException) as exc:
        uc.transfer(
            source_account_id=account_on_db.id,
            destination_account_id=account_on_db_different_user.id,
            amount=1300,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )
    assert exc.value.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_transaction_deposit(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    uc.deposit(
        source_account_id=account_on_db.id,
        amount=300,
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )

    transaction_on_db = db_session.query(TransactionModel).first()

    source_account = (
        db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
    )

    assert transaction_on_db is not None
    assert transaction_on_db.source_account == account_on_db
    assert transaction_on_db.amount == 300
    assert source_account.balance == 600


def test_transaction_deposit_invalid(
    db_session, account_on_db, account_on_db_different_user
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    with pytest.raises(ValueError):
        uc.deposit(
            source_account_id=uuid.uuid4(),
            amount=100,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )

    assert account_on_db_different_user.user_id != account_on_db.user_id

    with pytest.raises(PermissionError):
        uc.deposit(
            source_account_id=account_on_db.id,
            amount=100,
            user_id=account_on_db_different_user.user_id,
            idempotency_key=uuid.uuid4(),
        )

    with pytest.raises(ValidationError):
        uc.deposit(
            source_account_id=account_on_db.id,
            amount=-100,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )


def test_transaction_withdraw(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    uc.withdraw(
        source_account_id=account_on_db.id,
        amount=300,
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )

    transaction_on_db = db_session.query(TransactionModel).first()

    source_account = (
        db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
    )

    assert transaction_on_db is not None
    assert transaction_on_db.source_account == account_on_db
    assert transaction_on_db.amount == 300
    assert source_account.balance == 0


def test_transaction_withdraw_invalid(
    db_session, account_on_db, account_on_db_different_user
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    with pytest.raises(ValueError):
        uc.withdraw(
            source_account_id=uuid.uuid4(),
            amount=100,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )

    with pytest.raises(ValidationError):
        uc.withdraw(
            source_account_id=account_on_db.id,
            amount=-100,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )

    assert account_on_db_different_user.user_id != account_on_db.user_id

    with pytest.raises(PermissionError):
        uc.withdraw(
            source_account_id=account_on_db.id,
            amount=400,
            user_id=account_on_db_different_user.user_id,
            idempotency_key=uuid.uuid4(),
        )
