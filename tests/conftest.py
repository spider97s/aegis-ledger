import pytest
import uuid
from sqlalchemy import text
from passlib.context import CryptContext
from unittest.mock import AsyncMock
from fastapi.testclient import TestClient

from app.core.rate_limiter import RateLimiter
from app.db.connection import Session, engine
from app.db.models import User as UserModel
from app.db.models import Account as AccountModel
from app.auth.jwt import create_access_token
from app.api.main import app

crypt_context = CryptContext(schemes=['sha256_crypt'])

@pytest.fixture()
def db_session():
    session = Session()

    try:
        yield session

    finally:
        session.close()

@pytest.fixture()
def user_on_db(db_session):
    user = UserModel(
        id = str(uuid.uuid4()),
        name="Testing",
        cpf='529.982.247-25',
        password=crypt_context.hash("Testing7!"),
        accounts=[]
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user

@pytest.fixture()
def another_user_on_db(db_session):
    user = UserModel(
        id = str(uuid.uuid4()),
        name="Other Another",
        cpf="123.456.789-09",
        password=crypt_context.hash("Testzing7!"),
        accounts=[]
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user

@pytest.fixture()
def account_on_db(db_session, user_on_db):
    account = AccountModel(
        id = uuid.uuid4(),
        name="Testing Account",
        balance=300.00,
        user_id=user_on_db.id
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account

@pytest.fixture()
def another_account_on_db(db_session, user_on_db):
    account = AccountModel(
        id = uuid.uuid4(),
        name="Antoher Testing",
        balance=300.00,
        user_id=user_on_db.id
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account

@pytest.fixture()
def account_on_db_different_user(db_session, another_user_on_db):
    account = AccountModel(
        id = uuid.uuid4(),
        name="Diff Testing",
        balance=300.00,
        user_id=another_user_on_db.id
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account

@pytest.fixture(autouse=True)
def clean_database():
    yield

    with engine.begin() as connection:
        connection.execute(
            text("""
                TRUNCATE TABLE transactions,
                               accounts,
                               users
                RESTART IDENTITY CASCADE
            """)
        )

@pytest.fixture
def auth_headers(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    return {
        "Authorization" : f"Bearer {token}"
    }

@pytest.fixture
def test_app(monkeypatch):
    redis_mock = AsyncMock()

    # simula a primeira requisição dentro da janela
    redis_mock.eval.return_value = [1, 60]

    monkeypatch.setattr(
        "app.core.lifespan.create_redis_client",
        lambda: redis_mock
    )

    return app

@pytest.fixture
def client(test_app):
    with TestClient(test_app) as test_client:
        yield test_client