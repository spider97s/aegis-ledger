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

def test_invalid_balace(db_session):
    user = UserCreate(
        name="Testing Spiggas",
        cpf="529.982.247-25",
        password="Testing!1"
    )

    body = user.model_dump(mode='json')

    response = client.post('/user/register', json=body)

    assert response.status_code == status.HTTP_201_CREATED # 1 cria usuário 

    user_on_db = db_session.query(UserModel).first()

    account = AccountCreate(
        name="First Account",
        balance=500,
        user_id=user_on_db.id
    )

    body = account.model_dump(mode='json')
    
    response = client.post('/account/create', json=body) # 2 - cria conta 

    assert response.status_code == status.HTTP_201_CREATED

    account_on_db = db_session.query(AccountModel).first()

    deposit = TransactionInput(
        amount=500,
        source_account_id=account_on_db.id,
        destination_account_id=None
    )

    account_id = jsonable_encoder(account_on_db.id)
    body = deposit.model_dump(mode='json')

    response = client.post(f'/transaction/deposit/{account_id}', json=body) # 3 - deposita um valor

    assert response.status_code == status.HTTP_200_OK
    
    deposit = TransactionInput(
        amount=2000,
        source_account_id=account_on_db.id,
        destination_account_id=None
    )
    body = deposit.model_dump(mode='json')

    response = client.post(f'/transaction/withdraw/{account_id}', json=body) # 4 - sacar um valor maior que o saldo

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT # 5 - verificar o erro retornado

    balance = client.get(f'/account/balance/{account_id}')

    assert balance.json() == 1000.00 # 6 verifica que o saldo não foi alterado