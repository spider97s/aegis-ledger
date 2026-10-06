from fastapi import status
from fastapi.testclient import TestClient

from app.db.models import User as UserModel
from app.schemas.user import UserCreate 

from app.api.main import app

client = TestClient(app)

SAME_PASSWORD = "Testign!7z"

def test_same_password_accs(db_session):
    user = UserCreate(
        name="Spiggas",
        cpf="084.395.451.50",
        password=SAME_PASSWORD
    )

    body = user.model_dump(mode="json")

    response = client.post("/user/register",json=body)

    assert response.status_code == status.HTTP_201_CREATED

    another_user = UserCreate(
        name="Not Spiggas",
        cpf="504.660.461.20",
        password=SAME_PASSWORD
    )

    body = another_user.model_dump(mode="json")

    response = client.post("/user/register",json=body)

    assert response.status_code == status.HTTP_201_CREATED

    # Querys 
    accounts = db_session.query(UserModel).all()

    assert accounts is not None
    assert accounts[0].password != accounts[1].password