import uuid

from fastapi.testclient import TestClient
from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.schemas.user import UserCreate 
from app.db.models import User as UserModel
from app.api.main import app

client = TestClient(app)

def test_register_user_route(db_session):
    user = UserCreate(
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!',
    )
    body = user.model_dump()

    response = client.post('/user/register', json=body)

    assert response.status_code == status.HTTP_201_CREATED

    user_on_db = db_session.query(UserModel).first()

    assert user_on_db is not None
    assert user_on_db.name == user.name
    assert user_on_db.cpf == user.cpf

def test_register_user_invalid(user_on_db):
    user = UserCreate(
        name=user_on_db.name,
        cpf='529.982.247-25',
        password='Testing1!',
    )
    body = user.model_dump()

    response = client.post('/user/register', json=body)

    assert response.status_code == status.HTTP_400_BAD_REQUEST

def test_login_user(user_on_db):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testing7!"
    }

    response = client.post('/user/login', json=body)
    data = response.json()

    assert response.status_code == status.HTTP_200_OK

    assert data["user"]["id"] == str(user_on_db.id) # melhorar isso aqui
    assert data["user"]["name"] == user_on_db.name
    assert data["user"]["cpf"] == user_on_db.cpf 

def test_login_user_invalid():
    body = {
        "cpf": "529.982.247-25",
        "password": "Testing7!"
    }

    response = client.post('/user/login', json=body)

    assert response.status_code == status.HTTP_404_NOT_FOUND

def test_login_user_invalid_password(user_on_db):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testizng7!"
    }

    response = client.post('/user/login', json=body)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED

def test_login_user_with_account(user_on_db, account_on_db):
    body = {
        "cpf": user_on_db.cpf,
        "password": "Testing7!"
    }

    response = client.post('/user/login', json=body)
    data = response.json()
    assert response.status_code == status.HTTP_200_OK

    assert data["user"]["id"] == str(user_on_db.id) 
    assert data["user"]["name"] == user_on_db.name
    assert data["user"]["cpf"] == user_on_db.cpf 

    assert data["user"]["accounts"][0]["id"] == str(account_on_db.id)
    assert data["user"]["accounts"][0]["name"] == account_on_db.name
    assert data["user"]["accounts"][0]["balance"] == str(account_on_db.balance)

def test_get_user_route(user_on_db):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.get(f'user/{user_id}')
    data = response.json()

    assert response.status_code == status.HTTP_200_OK

    assert data["cpf"] == user_on_db.cpf 
    assert data["name"] == user_on_db.name 

def test_get_user_route_invalid_id():
    user_id = jsonable_encoder(uuid.uuid4())

    response = client.get(f'user/{user_id}')

    assert response.status_code == status.HTTP_404_NOT_FOUND

def test_delete_user_route(db_session, user_on_db):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.delete(f'user/delete/{user_id}')

    assert response.status_code == status.HTTP_200_OK

    user = db_session.query(UserModel).filter_by(id=user_id).first()

    assert user is None 

def test_delete_user_route_invalid(user_on_db, account_on_db):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.delete(f'user/delete/{user_id}')

    assert response.status_code == status.HTTP_409_CONFLICT
    
def test_delete_user_route_invalid_id():
    user_id = jsonable_encoder(uuid.uuid4())

    response = client.delete(f'user/delete/{user_id}')

    assert response.status_code == status.HTTP_404_NOT_FOUND