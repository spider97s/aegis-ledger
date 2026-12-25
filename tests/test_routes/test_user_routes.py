import uuid

from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.db.models import User as UserModel
from app.schemas.user import UserCreate


def get_auth_headers(client, cpf, password="Testing7!"):
    """Realiza login e retorna o header de autenticação."""

    response = client.post(
        "/user/login",
        json={
            "cpf": cpf,
            "password": password,
        },
    )

    assert response.status_code == status.HTTP_200_OK

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def create_another_user(client):
    """Cria outro usuário para testar acesso a recursos de terceiros."""

    user = UserCreate(
        name="Another User",
        cpf="111.444.777-35",
        password="Testing1!",
    )

    response = client.post(
        "/user/register",
        json=user.model_dump(),
    )

    assert response.status_code == status.HTTP_201_CREATED

    return response.json()


# Register


def test_register_user_route(db_session, client):
    user = UserCreate(
        name="Testing",
        cpf="529.982.247-25",
        password="Testing1!",
    )

    body = user.model_dump()

    response = client.post("/user/register", json=body)

    assert response.status_code == status.HTTP_201_CREATED

    user_on_db = db_session.query(UserModel).first()

    assert user_on_db is not None
    assert user_on_db.name == user.name
    assert user_on_db.cpf == user.cpf


def test_register_user_invalid(user_on_db, client):
    user = UserCreate(
        name=user_on_db.name,
        cpf="529.982.247-25",
        password="Testing1!",
    )

    body = user.model_dump()

    response = client.post("/user/register", json=body)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["code"] == "CPF_ALREADY_REGISTERED"


# login


def test_login_user(user_on_db, client):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testing7!",
    }

    response = client.post("/user/login", json=body)

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert "access_token" in data
    assert "token_type" in data


def test_login_user_invalid(client):
    body = {
        "cpf": "529.982.247-25",
        "password": "Testing7!",
    }

    response = client.post("/user/login", json=body)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["code"] == "INVALID_CREDENTIALS"
    assert response.json()["detail"] == "Credenciais inválidas."
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_user_invalid_password(user_on_db, client):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testizng7!",
    }

    response = client.post("/user/login", json=body)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["code"] == "INVALID_CREDENTIALS"
    assert response.json()["detail"] == "Credenciais inválidas."
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_user_with_account(user_on_db, client):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testing7!",
    }

    response = client.post("/user/login", json=body)

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert "access_token" in data
    assert "token_type" in data


# get user


def test_get_user_route(user_on_db, client):
    user_id = jsonable_encoder(user_on_db.id)

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.get(
        f"/user/{user_id}",
        headers=headers,
    )

    data = response.json()

    assert response.status_code == status.HTTP_200_OK

    assert data["cpf"] == user_on_db.cpf
    assert data["name"] == user_on_db.name


def test_get_user_route_without_authentication(user_on_db, client):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.get(f"/user/{user_id}")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_user_route_access_another_user(user_on_db, client):
    another_user = create_another_user(client)

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.get(
        f"/user/{another_user['id']}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_user_route_invalid_id(user_on_db, client):
    user_id = jsonable_encoder(uuid.uuid4())

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.get(
        f"/user/{user_id}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


# Delete


def test_delete_user_route(db_session, user_on_db, client):
    user_id = jsonable_encoder(user_on_db.id)

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.delete(
        f"/user/delete/{user_id}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_200_OK

    user = db_session.query(UserModel).filter_by(id=user_on_db.id).first()

    assert user is None


def test_delete_user_route_without_authentication(user_on_db, client):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.delete(f"/user/delete/{user_id}")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_delete_user_route_access_another_user(
    db_session,
    user_on_db,
    client,
):
    another_user = create_another_user(client)

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.delete(
        f"/user/delete/{another_user['id']}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

    # Garante que o usuário não foi excluído.
    user = db_session.query(UserModel).filter_by(id=another_user["id"]).first()

    assert user is not None


def test_delete_user_route_invalid(user_on_db, account_on_db, client):
    user_id = jsonable_encoder(user_on_db.id)

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.delete(
        f"/user/delete/{user_id}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_409_CONFLICT


def test_delete_user_route_invalid_id(user_on_db, client):
    user_id = jsonable_encoder(uuid.uuid4())

    headers = get_auth_headers(client, user_on_db.cpf)

    response = client.delete(
        f"/user/delete/{user_id}",
        headers=headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
