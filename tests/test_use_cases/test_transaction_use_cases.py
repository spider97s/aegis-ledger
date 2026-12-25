import uuid
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.idempotency import generate_transaction_hash
from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.exceptions.account import AccountNotFoundError, AccountOwnershipError
from app.exceptions.idempotency import IdempotencyStateError
from app.exceptions.transaction import (
    InsufficientBalanceError,
    InvalidDestinationAccountError,
)
from app.repository.idempotency import IdempotencyRepository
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

    with pytest.raises(InsufficientBalanceError) as exc:
        uc.transfer(
            source_account_id=account_on_db.id,
            destination_account_id=account_on_db_different_user.id,
            amount=1300,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )
    assert exc.value.code == "INSUFFICIENT_BALANCE"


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

    with pytest.raises(AccountNotFoundError):
        uc.deposit(
            source_account_id=uuid.uuid4(),
            amount=100,
            user_id=account_on_db.user_id,
            idempotency_key=uuid.uuid4(),
        )

    assert account_on_db_different_user.user_id != account_on_db.user_id

    with pytest.raises(AccountOwnershipError):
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

    with pytest.raises(AccountNotFoundError):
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

    with pytest.raises(AccountOwnershipError):
        uc.withdraw(
            source_account_id=account_on_db.id,
            amount=400,
            user_id=account_on_db_different_user.user_id,
            idempotency_key=uuid.uuid4(),
        )


def test_transaction_use_case_different_sessions():
    transaction_repository = MagicMock(spec=TransactionRepository)
    transaction_repository.db_session = MagicMock(spec=SQLAlchemySession)

    idempotency_repository = MagicMock(spec=IdempotencyRepository)
    idempotency_repository.db_session = MagicMock(spec=SQLAlchemySession)

    with pytest.raises(
        ValueError,
        match="Os repositories devem compartilhar a mesma sessão",
    ):
        TransactionUseCase(
            repository=transaction_repository,
            idempotency_repository=idempotency_repository,
        )


def test_transfer_without_destination(
    mocked_transaction_use_case,
):
    uc, session, transaction_rep, idempotency_rep = mocked_transaction_use_case

    with pytest.raises(InvalidDestinationAccountError) as exc:
        uc.transfer(
            source_account_id=uuid.uuid4(),
            destination_account_id=None,
            amount=Decimal("100.00"),
            user_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
        )

    assert exc.value.code == "INVALID_DESTINATION_ACCOUNT"
    assert exc.value.message == "Conta de destino obrigatória"

    session.rollback.assert_called_once()
    session.commit.assert_not_called()

    idempotency_rep.reserve.assert_not_called()
    transaction_rep.transfer.assert_not_called()

    assert uc.replayed is False


def test_idempotency_record_not_found(
    mocked_transaction_use_case,
):
    uc, session, transaction_rep, idempotency_rep = mocked_transaction_use_case

    idempotency_rep.reserve.return_value = True
    idempotency_rep.get.return_value = None

    with pytest.raises(IdempotencyStateError) as exc:
        uc.deposit(
            source_account_id=uuid.uuid4(),
            amount=Decimal("100.00"),
            user_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
        )

    assert exc.value.details == {"reason": "missing_record"}
    idempotency_rep.reserve.assert_called_once()
    idempotency_rep.get.assert_called_once()

    idempotency_rep.complete.assert_not_called()
    transaction_rep.lock_accounts.assert_not_called()
    transaction_rep.deposit.assert_not_called()

    session.rollback.assert_called_once()
    session.commit.assert_not_called()

    assert uc.replayed is False


@pytest.mark.parametrize(
    "completed_at, response_body, status_code",
    [
        (None, {"id": "transaction-id"}, 200),
        (datetime.now(UTC), None, 200),
        (datetime.now(UTC), {"id": "transaction-id"}, 500),
        (datetime.now(UTC), {"id": "transaction-id"}, None),
    ],
    ids=[
        "missing_completed_at",
        "missing_response_body",
        "invalid_status_code",
        "missing_status_code",
    ],
)
def test_inconsistent_idempotency_record(
    mocked_transaction_use_case,
    completed_at,
    response_body,
    status_code,
):
    uc, session, transaction_rep, idempotency_rep = mocked_transaction_use_case

    user_id = uuid.uuid4()
    account_id = uuid.uuid4()
    idempotency_key = uuid.uuid4()
    amount = Decimal("100.00")

    request_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=account_id,
        destination_account_id=None,
        amount=amount,
    )

    record = SimpleNamespace(
        request_hash=request_hash,
        completed_at=completed_at,
        response_body=response_body,
        status_code=status_code,
    )

    account = SimpleNamespace(
        id=account_id,
        user_id=user_id,
    )

    idempotency_rep.reserve.return_value = False
    idempotency_rep.get.return_value = record

    transaction_rep._get_acc_by_id.return_value = account

    with pytest.raises(IdempotencyStateError) as exc:
        uc.deposit(
            source_account_id=account_id,
            amount=amount,
            user_id=user_id,
            idempotency_key=idempotency_key,
        )

    if completed_at is None:
        expected_reason = "missing_completed_at"
    elif response_body is None:
        expected_reason = "missing_response_body"
    elif status_code is None:
        expected_reason = "missing_status_code"
    else:
        expected_reason = "invalid_status_code"
    assert exc.value.details == {"reason": expected_reason}
    idempotency_rep.reserve.assert_called_once()
    idempotency_rep.get.assert_called_once()

    transaction_rep._get_acc_by_id.assert_called_once_with(id=account_id)

    transaction_rep.deposit.assert_not_called()
    transaction_rep.lock_accounts.assert_not_called()
    idempotency_rep.complete.assert_not_called()

    session.rollback.assert_called_once()
    session.commit.assert_not_called()

    assert uc.replayed is False


def test_idempotency_invalid_response_body(mocked_transaction_use_case):
    uc, session, transaction_rep, idempotency_rep = mocked_transaction_use_case
    user_id, account_id, key = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    amount = Decimal("100.00")
    idempotency_rep.reserve.return_value = False
    idempotency_rep.get.return_value = SimpleNamespace(
        request_hash=generate_transaction_hash(
            operation="deposit",
            source_account_id=account_id,
            destination_account_id=None,
            amount=amount,
        ),
        completed_at=datetime.now(UTC),
        response_body={"id": "invalid-uuid"},
        status_code=200,
    )
    transaction_rep._get_acc_by_id.return_value = SimpleNamespace(
        id=account_id, user_id=user_id
    )

    with pytest.raises(IdempotencyStateError) as exc:
        uc.deposit(account_id, amount, user_id, key)

    assert exc.value.details == {"reason": "invalid_response_body"}
    assert isinstance(exc.value.__cause__, ValidationError)
    session.rollback.assert_called_once()
    session.commit.assert_not_called()
    transaction_rep.deposit.assert_not_called()
    idempotency_rep.complete.assert_not_called()


def test_database_failure_rolls_back_shared_transaction(mocked_transaction_use_case):
    from sqlalchemy.exc import TimeoutError

    from app.exceptions.infrastructure import DatabaseTimeoutError

    uc, session, transaction_rep, idempotency_rep = mocked_transaction_use_case
    driver_error = TimeoutError("pool exhausted")
    idempotency_rep.reserve.side_effect = driver_error

    with pytest.raises(DatabaseTimeoutError) as exc:
        uc.deposit(uuid.uuid4(), Decimal("100"), uuid.uuid4(), uuid.uuid4())

    assert exc.value.__cause__ is driver_error
    session.rollback.assert_called_once()
    session.commit.assert_not_called()
    transaction_rep.deposit.assert_not_called()
    idempotency_rep.complete.assert_not_called()
