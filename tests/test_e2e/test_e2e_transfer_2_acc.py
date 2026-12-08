import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.schemas.accounts import AccountCreate
from app.schemas.statement import StatementInput, StatementOutput
from app.schemas.transaction import TransactionInput
from app.schemas.user import UserCreate
from app.types.transactionType import TransactionType


def test_transfer_between_accounts(db_session, client):
    user = UserCreate(
        name="Testing Spiggas", cpf="529.982.247-25", password="Testing!1"
    )

    body = user.model_dump(mode="json")

    response = client.post("/user/register", json=body)

    assert response.status_code == status.HTTP_201_CREATED  # 1 cria usuário A

    user_on_db = db_session.query(UserModel).first()

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    account = AccountCreate(name="First Account", balance=500, user_id=user_on_db.id)

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 2 - cria conta A

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    deposit = TransactionInput(
        amount=500.00, source_account_id=account_on_db.id, destination_account_id=None
    )

    id_account_a = jsonable_encoder(account_on_db.id)

    body = deposit.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{id_account_a}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 3 - depósito

    assert response.status_code == status.HTTP_200_OK

    user = UserCreate(
        name="Testing Another", cpf="123.456.789-09", password="Testing!4"
    )

    body = user.model_dump(mode="json")

    response = client.post("/user/register", json=body)  # 4 cria usuário B

    assert response.status_code == status.HTTP_201_CREATED

    another_user_on_db = db_session.query(UserModel).filter_by(name=user.name).first()

    token = create_access_token(user_id=another_user_on_db.id)

    another_headers = {"Authorization": f"Bearer {token}"}

    account = AccountCreate(
        name="First Account", balance=500, user_id=another_user_on_db.id
    )

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=another_headers
    )  # 5 - cria conta B

    assert response.status_code == status.HTTP_201_CREATED

    another_account_on_db = (
        db_session.query(AccountModel).filter_by(user_id=another_user_on_db.id).first()
    )

    transfer = TransactionInput(
        amount=500.00,
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id,
    )

    id_account_a = jsonable_encoder(account_on_db.id)
    id_account_b = jsonable_encoder(another_account_on_db.id)

    body = transfer.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{id_account_a}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 6 - transfere de conta A para conta B

    assert response.status_code == status.HTTP_200_OK

    balance_a = client.get(
        f"/account/balance/{id_account_a}", headers=headers
    )  # 7 - verifica saldo de A
    balance_b = client.get(
        f"/account/balance/{id_account_b}", headers=another_headers
    )  # 8 - verifica saldo de B

    assert balance_a.json() == 500.00
    assert balance_b.json() == 1000.00

    statement = StatementInput(
        account_id=account_on_db.id, type=None, start_date=None, end_date=None
    )

    body = statement.model_dump(mode="json")

    response = client.post(
        f"statement/{id_account_a}", json=body, headers=headers
    )  # 9 - verifica a transação

    assert response.status_code == status.HTTP_200_OK

    statement_out = StatementOutput.model_validate(response.json())

    assert statement_out.transactions[0].type == TransactionType.TRANSFER
    assert statement_out.transactions[0].amount == 500.0
    assert statement_out.transactions[0].source_account_id == account_on_db.id
    assert (
        statement_out.transactions[0].destination_account_id == another_account_on_db.id
    )

    assert statement_out.transactions[1].type == TransactionType.DEPOSIT
    assert statement_out.transactions[1].amount == 500
