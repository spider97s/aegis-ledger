import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.schemas.accounts import AccountCreate
from app.schemas.transaction import TransactionInput


def test_transfer_non_exis_acc(db_session, user_on_db, client):  # melhorar esse teste
    account = AccountCreate(name="Testing Acc", balance=500, user_id=user_on_db.id)

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 1 - cria conta

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()
    account_id = jsonable_encoder(account_on_db.id)

    assert account_id == response.json()["id"]
    assert account_on_db.name == response.json()["name"]

    deposit = TransactionInput(
        amount=500, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = deposit.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 2 - realiza depósito
    balance = client.get(f"/account/balance/{account_id}", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    assert balance.json() == 1000

    transfer = TransactionInput(
        amount=1000,
        source_account_id=account_on_db.id,
        destination_account_id=uuid.uuid4(),
    )

    body = transfer.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 3 - transferência para conta inexistente

    assert response.status_code == status.HTTP_404_NOT_FOUND  # 4 - verifica o erro

    balance = client.get(f"/account/balance/{account_id}", headers=headers)
    assert balance.json() == 1000  # 5 - garante que o saldo de origem continuo igual
