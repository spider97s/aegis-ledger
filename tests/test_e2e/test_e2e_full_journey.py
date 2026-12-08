import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.db.models import User as UserModel
from app.schemas.accounts import AccountCreate
from app.schemas.statement import StatementInput, StatementOutput
from app.schemas.transaction import TransactionInput
from app.schemas.user import UserCreate


def test_full_journey_happy_scenario(db_session, client):
    user = UserCreate(name="Testing User", cpf="529.982.247-25", password="Testign!7z")

    body = user.model_dump(mode="json")

    response = client.post("/user/register", json=body)  # 1 - cria usuário

    assert response.status_code == status.HTTP_201_CREATED

    user_on_db = db_session.query(UserModel).first()

    assert user_on_db is not None
    assert user_on_db.name == user.name
    assert user_on_db.cpf == user.cpf

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    account = AccountCreate(name="Testing Account", balance=500, user_id=user_on_db.id)

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 2 - cria conta

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    assert account_on_db is not None
    assert account_on_db.balance == 500
    assert account_on_db.user_id == user_on_db.id

    account_id = jsonable_encoder(account_on_db.id)

    response = client.get(
        f"account/balance/{account_id}", headers=headers
    )  # 3 - consulta saldo inicial

    assert response.json() == 500

    transaction_input = TransactionInput(
        amount=500, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = transaction_input.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 4 - realiza depósito

    assert response.status_code == status.HTTP_200_OK

    transaction_on_db = db_session.query(TransactionModel).first()

    assert transaction_on_db is not None
    assert transaction_on_db.amount == transaction_input.amount
    assert transaction_on_db.source_account_id == transaction_input.source_account_id

    response = client.get(
        f"account/balance/{account_id}", headers=headers
    )  # 5 - consulta saldo atualizado

    assert response.json() == 1000

    transaction_input = TransactionInput(
        amount=400, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = transaction_input.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 6 - realiza saque

    assert response.status_code == status.HTTP_200_OK

    response = client.get(
        f"account/balance/{account_id}", headers=headers
    )  # 7 - consulta saldo atualizado

    assert response.json() == 600

    statement_input = StatementInput(
        account_id=account_on_db.id, type=None, start_date=None, end_date=None
    )

    body = statement_input.model_dump(mode="json")

    response = client.post(
        f"statement/{account_id}", json=body, headers=headers
    )  # 8 - consulta histórico de transações

    assert response.status_code == status.HTTP_200_OK
    statement = StatementOutput.model_validate(response.json())

    assert len(statement.transactions) == 2
    assert statement.transactions[0].amount == 400
    assert statement.transactions[1].amount == 500
