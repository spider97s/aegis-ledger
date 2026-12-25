import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.db.models import Account as AccountModel
from app.schemas.accounts import AccountCreate, AccountOutput
from app.schemas.transaction import TransactionInput


def test_account_create_route(db_session, user_on_db, auth_headers, client):
    account = AccountCreate(name="Testing", balance=300.0, user_id=user_on_db.id)

    body = account.model_dump(mode="json")  # vai ser o padrão

    response = client.post("/account/create", json=body, headers=auth_headers)

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    assert account_on_db is not None
    assert account_on_db.name == account.name
    assert account_on_db.balance == account.balance
    assert account_on_db.user_id == user_on_db.id


def test_account_create_user_route_invalid(db_session, client):
    account = AccountCreate(name="Testing", balance=300.0, user_id=uuid.uuid4())

    token = create_access_token(user_id=account.user_id)

    headers = {"Authorization": f"Bearer {token}"}

    body = account.model_dump(mode="json")

    response = client.post("/account/create", json=body, headers=headers)
    account_on_db = db_session.query(AccountModel).first()

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert account_on_db is None


def test_account_update_name_route(db_session, account_on_db, auth_headers, client):
    id = jsonable_encoder(account_on_db.id)

    body = {"id": id, "name": "Testing Changes"}

    response = client.put("/account/update-name", json=body, headers=auth_headers)

    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(
        account_on_db
    )  # melhorar isso depois, usar mesma sessão do get_db_session da rota
    account_updated_on_db = (
        db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
    )

    assert account_updated_on_db.name == body["name"]


def test_account_update_name_route_invalid(client):
    id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=id)

    headers = {"Authorization": f"Bearer {token}"}

    body = {"id": id, "name": "Testing Changes"}

    response = client.put("/account/update-name", json=body, headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_account_check_balance_route(account_on_db, auth_headers, client):
    id = jsonable_encoder(account_on_db.id)

    response = client.get(f"/account/balance/{id}", headers=auth_headers)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == account_on_db.balance


def test_account_check_balance_route_invalid(client):
    id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=id)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.get(f"/account/balance/{id}", headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_account_delete_route(db_session, account_on_db, auth_headers, client):
    account_id = jsonable_encoder(account_on_db.id)

    withdraw = TransactionInput(
        amount=300,
        source_account_id=account_on_db.id,
        destination_account_id=None,
    )

    withdraw_response = client.post(
        f"/transaction/withdraw/{account_id}",
        json=withdraw.model_dump(mode="json"),
        headers={
            **auth_headers,
            "Idempotency-Key": str(uuid.uuid4()),
        },
    )

    assert withdraw_response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db)

    assert account_on_db.balance == 0

    response = client.delete(
        f"/account/delete/{account_id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK


def test_account_delete_route_invalid(account_on_db, client):
    id = jsonable_encoder(account_on_db.id)

    token = create_access_token(user_id=id)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.delete(f"/account/delete/{id}", headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_account_delete_route_invalid_id(client):
    id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=id)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.delete(f"/account/delete/{id}", headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_account_route(account_on_db, auth_headers, client):
    id = jsonable_encoder(account_on_db.id)

    response = client.get(f"/account/{id}", headers=auth_headers)

    assert response.status_code == status.HTTP_200_OK

    account_out = AccountOutput.model_validate(response.json())

    assert account_out.id == account_on_db.id
    assert account_out.balance == account_on_db.balance


def test_get_account_route_invalid(client):
    id = jsonable_encoder(uuid.uuid4())

    token = create_access_token(user_id=id)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.get(f"/account/{id}", headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_account_create_cannot_use_another_owner(
    db_session, client, auth_headers, another_user_on_db
):
    account = AccountCreate(
        name="Testing", balance=300, user_id=another_user_on_db.id
    )
    response = client.post(
        "/account/create", json=account.model_dump(mode="json"), headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_OWNERSHIP_REQUIRED"
    assert db_session.query(AccountModel).count() == 0


def test_account_owner_mismatch_is_forbidden(
    client, auth_headers, account_on_db_different_user
):
    response = client.get(
        f"/account/{account_on_db_different_user.id}", headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_OWNERSHIP_REQUIRED"
    assert "WWW-Authenticate" not in response.headers
