import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Transaction as TransactionModel
from app.schemas.transaction import TransactionInput


def test_transaction_deposit_route(db_session, account_on_db, auth_headers, client):

    source_account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=300.0,
        source_account_id=account_on_db.id,  # remover redudância
        destination_account_id=None,
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{source_account_id}",
        json=body,
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db)

    transaction_on_db = db_session.query(TransactionModel).first()

    assert transaction_on_db is not None
    assert transaction_on_db.source_account == account_on_db
    assert transaction_on_db.source_account.id == account_on_db.id
    assert account_on_db.balance == 600


def test_transaction_deposit_route_invalid(client):
    source_account_id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=source_account_id)

    headers = {"Authorization": f"Bearer {token}"}

    transaction = TransactionInput(
        amount=300.0, source_account_id=source_account_id, destination_account_id=None
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{source_account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_transaction_transfer_route(
    db_session, account_on_db, account_on_db_different_user, auth_headers, client
):
    source_account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=300,
        source_account_id=account_on_db.id,
        destination_account_id=account_on_db_different_user.id,
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{source_account_id}",
        json=body,
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db)
    db_session.refresh(account_on_db_different_user)

    transaction_on_db = db_session.query(TransactionModel).first()

    assert transaction_on_db is not None
    assert transaction_on_db.source_account_id == account_on_db.id
    assert transaction_on_db.destination_account_id == account_on_db_different_user.id

    assert account_on_db.balance == 0
    assert account_on_db_different_user.balance == 600


def test_transaction_transfer_same_account_route(
    db_session, account_on_db, another_account_on_db, auth_headers, client
):
    source_account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=300,
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id,
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{source_account_id}",
        json=body,
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db)
    db_session.refresh(another_account_on_db)

    transaction_on_db = db_session.query(TransactionModel).first()

    assert transaction_on_db is not None
    assert transaction_on_db.source_account_id == account_on_db.id
    assert transaction_on_db.destination_account_id == another_account_on_db.id

    assert account_on_db.balance == 0
    assert another_account_on_db.balance == 600


def test_transaction_transfer_route_invalid(client):
    token = create_access_token(user_id=jsonable_encoder(uuid.uuid4()))

    headers = {"Authorization": f"Bearer {token}"}

    transaction = TransactionInput(
        amount=300, source_account_id=uuid.uuid4(), destination_account_id=uuid.uuid4()
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        "/transaction/transfer",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_transaction_withdraw_route(db_session, account_on_db, auth_headers, client):

    source_account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=300.0, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{source_account_id}",
        json=body,
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db)

    transaction_on_db = db_session.query(TransactionModel).first()

    assert transaction_on_db is not None
    assert transaction_on_db.source_account == account_on_db
    assert transaction_on_db.source_account.id == account_on_db.id
    assert account_on_db.balance == 0


def test_transaction_withdraw_route_invalid(account_on_db, client):
    source_account_id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=source_account_id)

    headers = {"Authorization": f"Bearer {token}"}

    transaction = TransactionInput(
        amount=300.0, source_account_id=source_account_id, destination_account_id=None
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{source_account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED

    source_account_id = jsonable_encoder(account_on_db.id)

    token = create_access_token(user_id=account_on_db.user_id)

    headers = {"Authorization": f"Bearer {token}"}

    transaction = TransactionInput(
        amount=600.0, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{source_account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["detail"] == "Saldo indisponível"


def test_transaction_non_destinantion_id(account_on_db, auth_headers, client):
    source_account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=100.0, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{source_account_id}",
        json=body,
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["detail"] == "Conta de destino obrigatória"


def test_transaction_source_account_not_found(client, auth_headers):
    account_id = str(uuid.uuid4())
    response = client.post(
        f"/transaction/deposit/{account_id}",
        json={
            "amount": "100.00",
            "source_account_id": account_id,
            "destination_account_id": None,
        },
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 404
    assert response.json()["code"] == "ACCOUNT_NOT_FOUND"
    assert response.headers["content-type"].startswith("application/problem+json")


def test_transaction_source_account_not_owned(
    client, auth_headers, account_on_db_different_user
):
    account_id = str(account_on_db_different_user.id)
    response = client.post(
        f"/transaction/deposit/{account_id}",
        json={
            "amount": "100.00",
            "source_account_id": account_id,
            "destination_account_id": None,
        },
        headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_OWNERSHIP_REQUIRED"
