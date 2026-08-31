import uuid

from fastapi.testclient import TestClient
from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.schemas.statement import StatementInput
from app.api.main import app

client = TestClient(app)

def test_get_statment(account_on_db):
    id = jsonable_encoder(account_on_db.id)

    statement_input = StatementInput(
        account_id=account_on_db.id,
        type=None,
        start_date=None,
        end_date=None 
    )  

    body = statement_input.model_dump(mode='json')

    response = client.post(f'/statement/{id}',json=body)

    assert response.status_code == status.HTTP_200_OK

def test_get_statement_invalid_id():
    id = jsonable_encoder(uuid.uuid4())

    statement_input = StatementInput(
        account_id=uuid.uuid4(),
        type=None,
        start_date=None,
        end_date=None 
    ) 

    body = statement_input.model_dump(mode='json')

    response = client.post(f'/statement/{id}',json=body)

    assert response.status_code == status.HTTP_404_NOT_FOUND