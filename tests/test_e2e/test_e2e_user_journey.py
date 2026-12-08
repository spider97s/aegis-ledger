import uuid
from decimal import Decimal

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.schemas.accounts import AccountCreate
from app.schemas.statement import StatementInput, StatementOutput
from app.schemas.transaction import TransactionInput
from app.schemas.user import UserCreate, UserLogin


def test_user_journey(db_session, account_on_db_different_user, client):
    user = UserCreate(name="Testing", cpf="529.982.247-25", password="Testing!z2")

    body = user.model_dump(mode="json")

    response = client.post("/user/register", json=body)  # 1 - Cria conta

    assert response.status_code == status.HTTP_201_CREATED

    user_on_db = db_session.query(UserModel).filter_by(cpf=user.cpf).first()

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    assert user_on_db is not None
    assert user_on_db.cpf == user.cpf

    acc = AccountCreate(name="Spiggas Account", balance=100, user_id=user_on_db.id)

    body = acc.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 2 - cria conta

    assert response.status_code == status.HTTP_201_CREATED

    acc_on_db = db_session.query(AccountModel).filter_by(user_id=user_on_db.id).first()

    assert acc_on_db is not None
    assert acc_on_db.balance == acc.balance

    user_login = UserLogin(cpf=user.cpf, password=user.password)

    body = user_login.model_dump(mode="json")

    response = client.post("/user/login", json=body, headers=headers)  # 3 - faz login

    assert response.status_code == status.HTTP_200_OK

    transaction = TransactionInput(
        amount=900,
        source_account_id=acc_on_db.id,
        destination_account_id=None,
    )

    account_id = jsonable_encoder(acc_on_db.id)

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 4 - realiza depósito

    assert response.status_code == status.HTTP_200_OK

    transaction = TransactionInput(
        amount=500,
        source_account_id=account_id,
        destination_account_id=account_on_db_different_user.id,
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 5 - realiza transação

    assert response.status_code == status.HTTP_200_OK
    assert Decimal(str(response.json()["amount"])) == transaction.amount

    response = client.get(
        f"account/balance/{account_id}", headers=headers
    )  # 6 - verifica o saldo
    db_session.refresh(acc_on_db)

    assert response.json() == acc_on_db.balance

    transaction = TransactionInput(
        amount=acc_on_db.balance,
        source_account_id=acc_on_db.id,
        destination_account_id=None,
    )

    body = transaction.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 7 realiza saque

    assert response.status_code == status.HTTP_200_OK

    statement = StatementInput(
        account_id=acc_on_db.id, type=None, start_date=None, end_date=None
    )

    body = statement.model_dump(mode="json")

    response = client.post(
        f"/statement/{account_id}", json=body, headers=headers
    )  # 8 - pede o extrato
    statement_out = StatementOutput.model_validate(response.json())

    assert response.status_code == status.HTTP_200_OK
    assert len(statement_out.transactions) == 3

    response = client.delete(
        f"account/delete/{account_id}", headers=headers
    )  # 9 - a conta do usuário é deletada

    assert response.status_code == status.HTTP_200_OK

    response = client.get(
        f"account/{account_id}", headers=headers
    )  # 10 - garante que ela não existe mais

    assert response.status_code == status.HTTP_404_NOT_FOUND

    user_id = jsonable_encoder(user_on_db.id)

    response = client.delete(
        f"user/delete/{user_id}", headers=headers
    )  # 11 - deleta usuário

    assert response.status_code == status.HTTP_200_OK

    user_exists = db_session.query(UserModel).filter_by(id=user_id).first()

    assert user_exists is None  # 12 - garante que ele não existe mais
