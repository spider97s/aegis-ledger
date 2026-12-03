import pytest
import uuid

from fastapi import status
from fastapi.exceptions import HTTPException

from app.repository.transaction import TransactionRepository
from app.schemas.transaction import Transaction, TransactionInput, TransactionOutput
from app.types.transactionType import TransactionType


def test_transaction_repository_transfer_acc_not_found(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.TRANSFER,
        amount=300.0,
        source_account_id=uuid.uuid4(),
        destination_account_id=account_on_db.id,
    )

    with pytest.raises(HTTPException) as exc:
        rep.transfer(transaction=transaction)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


def test_transaction_repository_deposit_invalid_amount(
    db_session, account_on_db, another_account_on_db
):
    rep = TransactionRepository(db_session=db_session)

    # o método model_construct(), que instancia um modelo sem executar suas validações.
    transaction = Transaction.model_construct(
        id=uuid.uuid4(),
        type=TransactionType.DEPOSIT,
        amount=-1,
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id,
    )

    with pytest.raises(HTTPException) as exc:
        rep.deposit(transaction=transaction)

    assert exc.value.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_transaction_repository_deposit_account_not_found(
    db_session, another_account_on_db
):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.DEPOSIT,
        amount=100,
        source_account_id=uuid.uuid4(),
        destination_account_id=another_account_on_db.id,
    )

    with pytest.raises(HTTPException) as exc:
        rep.deposit(transaction=transaction)

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST


def test_transacion_repository_withdraw_invalid_amount(db_session, account_on_db):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction.model_construct(
        id=uuid.uuid4(),
        type=TransactionType.WITHDRAW,
        amount=0,
        source_account_id=account_on_db.id,
        destination_account_id=None,
    )

    with pytest.raises(HTTPException) as exc:
        rep.withdraw(transaction=transaction)

    assert exc.value.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_transacion_repository_withdraw_account_not_found(db_session):
    rep = TransactionRepository(db_session=db_session)

    transaction = Transaction(
        id=uuid.uuid4(),
        type=TransactionType.WITHDRAW,
        amount=100,
        source_account_id=uuid.uuid4(),
        destination_account_id=None,
    )

    with pytest.raises(HTTPException) as exc:
        rep.withdraw(transaction=transaction)

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
