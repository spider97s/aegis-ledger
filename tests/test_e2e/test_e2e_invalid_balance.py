import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.schemas.accounts import AccountCreate
from app.schemas.transaction import TransactionInput
from app.schemas.user import UserCreate


def test_invalid_balace(db_session, client):
    user = UserCreate(
        name="Testing Spiggas", cpf="529.982.247-25", password="Testing!1"
    )

    body = user.model_dump(mode="json")

    response = client.post("/user/register", json=body)

    assert response.status_code == status.HTTP_201_CREATED  # 1 cria usuário

    user_on_db = db_session.query(UserModel).first()

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    account = AccountCreate(name="First Account", balance=500, user_id=user_on_db.id)

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 2 - cria conta

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    deposit = TransactionInput(
        amount=500, source_account_id=account_on_db.id, destination_account_id=None
    )

    account_id = jsonable_encoder(account_on_db.id)
    body = deposit.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 3 - deposita um valor

    assert response.status_code == status.HTTP_200_OK

    deposit = TransactionInput(
        amount=2000, source_account_id=account_on_db.id, destination_account_id=None
    )
    body = deposit.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 4 - sacar um valor maior que o saldo

    assert (
        response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    )  # 5 - verificar o erro retornado

    assert response.json()["detail"] == "Saldo indisponível"

    balance = client.get(f"/account/balance/{account_id}", headers=headers)

    assert balance.json() == 1000.00  # 6 verifica que o saldo não foi alterado
