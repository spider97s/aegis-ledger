from fastapi.testclient import TestClient
from fastapi.encoders import jsonable_encoder
from fastapi import status

from app.db.models import Account as AccountModel
from app.db.models import User as UserModel 

from app.schemas.user import UserCreate
from app.schemas.accounts import AccountCreate

from app.schemas.transaction import TransactionInput

from app.api.main import app

client = TestClient(app)

def test_transfer_invalid_balance(db_session, user_on_db):
    account = AccountCreate(
        name="Account One",
        balance=500,
        user_id=user_on_db.id 
    )

    body = account.model_dump(mode='json')

    response = client.post('/account/create', json=body) # 1 - cria a 1 conta
    account_id = response.json()['id']

    assert response.status_code == status.HTTP_201_CREATED

    account_2 = AccountCreate(
        name="Account Two",
        balance=500,
        user_id=user_on_db.id 
    )
    
    body = account_2.model_dump(mode='json')

    response = client.post('/account/create', json=body) # 2 - cria a 2 conta
    account2_id = response.json()['id']

    assert response.status_code == status.HTTP_201_CREATED 

    deposit = TransactionInput(
        amount=100,
        source_account_id=account_id,
        destination_account_id=None
    )

    body = deposit.model_dump(mode='json')

    response = client.post(f'/transaction/deposit/{account_id}', json=body) # 3 - depósito

    assert response.status_code == status.HTTP_200_OK

    transfer = TransactionInput(
        amount=1000,
        source_account_id=account_id,
        destination_account_id=account2_id
    )
    body = transfer.model_dump(mode='json')

    response = client.post(f'/transaction/transfer/{account_id}', json=body) # 4 - tentativa de transferência de valor inválido

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    balance_account = client.get(f'/account/balance/{account_id}')
    balance_account2 = client.get(f'/account/balance/{account2_id}')

    # 5 - garatindo que o saldo das contas não foram alterados
    assert balance_account.json() == 600 
    assert balance_account2.json() == 500