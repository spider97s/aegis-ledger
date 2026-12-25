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
        headers=auth_headers,
    )

    assert statement_response.status_code == status.HTTP_200_OK

    response_data = statement_response.json()

    assert response_data["account_id"] == account_id
    assert response_data["transactions"][0]["amount"] == "100"


def test_get_statement_invalid_id(client, auth_headers):
    id = jsonable_encoder(uuid.uuid4())

    statement_input = StatementInput(
        account_id=uuid.uuid4(), type=None, start_date=None, end_date=None
    )

    body = statement_input.model_dump(mode="json")

    response = client.post(f"/statement/{id}", json=body, headers=auth_headers)

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_statement_requires_authentication(client, account_on_db):
    account_id = str(account_on_db.id)
    response = client.post(
        f"/statement/{account_id}",
        json={
            "account_id": account_id,
            "type": None,
            "start_date": None,
            "end_date": None,
        },
    )
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_get_statement_only_owner(client, auth_headers, account_on_db_different_user):
    account_id = str(account_on_db_different_user.id)
    response = client.post(
        f"/statement/{account_id}",
        json={
            "account_id": account_id,
            "type": None,
            "start_date": None,
            "end_date": None,
        },
        headers=auth_headers,
    )
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_OWNERSHIP_REQUIRED"
    assert "transactions" not in response.json()
    assert "current_balance" not in response.json()


def test_get_statement_invalid_period(client, account_on_db, auth_headers):
    account_id = str(account_on_db.id)
    response = client.post(
        f"/statement/{account_id}",
        json={
            "account_id": account_id,
            "type": None,
            "start_date": "2026-12-02T00:00:00",
            "end_date": "2026-12-01T00:00:00",
        },
        headers=auth_headers,
    )
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_STATEMENT_PERIOD"
