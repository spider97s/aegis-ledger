import pytest
import uuid

from fastapi.testclient import TestClient
from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.schemas.accounts import Account, AccountCreate, AccountOutput 
from app.db.models import Account as AccountModel
from app.api.main import app

client = TestClient(app)

def test_account_create_route(db_session, user_on_db):
    account= AccountCreate(
        name="Testing",
        balance=300.0,
        user_id=user_on_db.id
    )

    body = account.model_dump(mode='json') # vai ser o padrão 

    response = client.post('/account/create', json=body)

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    assert account_on_db is not None
    assert account_on_db.name == account.name
    assert account_on_db.balance == account.balance
    assert account_on_db.user_id == user_on_db.id

def test_account_create_user_route_invalid(db_session):
    account= AccountCreate(
        name="Testing",
        balance=300.0,
        user_id=uuid.uuid4()
    )

    body = account.model_dump(mode='json') # vai ser o padrão 

    response = client.post('/account/create', json=body)
    account_on_db = db_session.query(AccountModel).first()

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert account_on_db is None

def test_account_update_name_route(db_session, account_on_db):
    id = jsonable_encoder(account_on_db.id)

    body = {
        "name": "Testing Changes"
    }

    response = client.put(f'/account/update-name/{id}', json=body)
    
    assert response.status_code == status.HTTP_200_OK

    db_session.refresh(account_on_db) # melhorar isso depois, usar mesma sessão do get_db_session da rota
    account_updated_on_db = db_session.query(AccountModel).filter_by(id=account_on_db.id).first()

    assert account_updated_on_db.name == body['name']

def test_account_update_name_route_invalid():
    id = jsonable_encoder(uuid.uuid4())

    body = {
        "name": "Testing Changes"
    }

    response = client.put(f'/account/update-name/{id}', json=body)

    assert response.status_code == status.HTTP_404_NOT_FOUND

def test_account_check_balance_route(account_on_db):
    id = jsonable_encoder(account_on_db.id)

    response = client.get(f'/account/balance/{id}')
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == account_on_db.balance # melhorar isso dps, criar um schema de retorno do balance

def test_account_check_balance_route_invalid():
    id = jsonable_encoder(uuid.uuid4())

    response = client.get(f'/account/balance/{id}')
    
    assert response.status_code == status.HTTP_404_NOT_FOUND