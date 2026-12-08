import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.schemas.accounts import AccountCreate
from app.schemas.statement import StatementInput, StatementOutput
from app.schemas.transaction import TransactionInput
from app.types.transactionType import TransactionType


def test_transactions_historic(
    db_session, user_on_db, account_on_db_different_user, client
):
    account = AccountCreate(name="Testing", balance=500, user_id=user_on_db.id)

    token = create_access_token(user_id=user_on_db.id)

    headers = {"Authorization": f"Bearer {token}"}

    body = account.model_dump(mode="json")

    response = client.post(
        "/account/create", json=body, headers=headers
    )  # 1 - cria conta

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = (
        db_session.query(AccountModel).filter_by(user_id=user_on_db.id).first()
    )
    account_id = jsonable_encoder(account_on_db.id)

    assert account_on_db is not None
    assert account_on_db.name == account.name
    assert account_on_db.balance == account.balance

    deposit = TransactionInput(
        amount=500, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = deposit.model_dump(mode="json")

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 2 - realiza depósito

    assert response.status_code == status.HTTP_200_OK

    withdraw = TransactionInput(
        amount=500, source_account_id=account_on_db.id, destination_account_id=None
    )

    body = withdraw.model_dump(mode="json")

    response = client.post(
        f"/transaction/withdraw/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 3 - realiza saque

    assert response.status_code == status.HTTP_200_OK

    transfer = TransactionInput(
        amount=500,
        source_account_id=account_on_db.id,
        destination_account_id=account_on_db_different_user.id,
    )

    body = transfer.model_dump(mode="json")

    response = client.post(
        f"/transaction/transfer/{account_id}",
        json=body,
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
    )  # 4 - realiza transferência

    assert response.status_code == status.HTTP_200_OK

    # 5 consulta histórico

    deposit_statement = StatementInput(
        account_id=account_on_db.id,
        type=TransactionType.DEPOSIT,
        start_date=None,
        end_date=None,
    )

    body = deposit_statement.model_dump(mode="json")

    response = client.post(f"/statement/{account_id}", json=body, headers=headers)

    assert response.status_code == status.HTTP_200_OK

    deposit_output = StatementOutput.model_validate(response.json())

    assert deposit_output.transactions[0].source_account_id == account_on_db.id
    assert deposit_output.transactions[0].amount == 500

    withdraw_statement = StatementInput(
        account_id=account_on_db.id,
        type=TransactionType.WITHDRAW,
        start_date=None,
        end_date=None,
    )

    body = withdraw_statement.model_dump(mode="json")

    response = client.post(f"/statement/{account_id}", json=body, headers=headers)

    assert response.status_code == status.HTTP_200_OK

    withdraw_output = StatementOutput.model_validate(response.json())

    assert withdraw_output.transactions[0].source_account_id == account_on_db.id
    assert withdraw_output.transactions[0].amount == 500

    transfer_statement = StatementInput(
        account_id=account_on_db.id,
        type=TransactionType.TRANSFER,
        start_date=None,
        end_date=None,
    )

    body = transfer_statement.model_dump(mode="json")

    response = client.post(f"/statement/{account_id}", json=body, headers=headers)

    assert response.status_code == status.HTTP_200_OK

    transfer_output = StatementOutput.model_validate(response.json())

    assert transfer_output.transactions[0].source_account_id == account_on_db.id
    assert (
        transfer_output.transactions[0].destination_account_id
        == account_on_db_different_user.id
    )
    assert transfer_output.transactions[0].amount == 500
