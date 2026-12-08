import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.schemas.statement import StatementInput
from app.schemas.transaction import TransactionInput


def test_get_statement(client, account_on_db, another_account_on_db, auth_headers):
    account_id = jsonable_encoder(account_on_db.id)

    transaction = TransactionInput(
        amount=100,
        source_account_id=account_on_db.id,
        destination_account_id=None,
    )

    transaction_response = client.post(
        f"/transaction/deposit/{account_id}",
        json=transaction.model_dump(mode="json"),
        headers={
            **auth_headers,
            "Idempotency-Key": str(uuid.uuid4()),
        },
    )

    assert transaction_response.status_code == status.HTTP_200_OK

    statement_input = StatementInput(
        account_id=account_on_db.id,
        type=None,
        start_date=None,
        end_date=None,
    )

    statement_response = client.post(
        f"/statement/{account_id}",
        json=statement_input.model_dump(mode="json"),
    )

    assert statement_response.status_code == status.HTTP_200_OK

    response_data = statement_response.json()

    assert response_data["account_id"] == account_id
    assert response_data["transactions"][0]["amount"] == "100"


def test_get_statement_invalid_id(client):
    id = jsonable_encoder(uuid.uuid4())

    statement_input = StatementInput(
        account_id=uuid.uuid4(), type=None, start_date=None, end_date=None
    )

    body = statement_input.model_dump(mode="json")

    response = client.post(f"/statement/{id}", json=body)

    assert response.status_code == status.HTTP_404_NOT_FOUND
