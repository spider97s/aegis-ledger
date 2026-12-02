import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from passlib.context import CryptContext
from sqlalchemy import text

from app.api.main import create_app
from app.auth.jwt import create_access_token
from app.db.connection import Session, engine
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel

crypt_context = CryptContext(schemes=["sha256_crypt"])


# =========================
# Database fixtures
# =========================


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
        id=str(uuid.uuid4()),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing7!"),
        accounts=[],
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user


@pytest.fixture()
def another_user_on_db(db_session):
    user = UserModel(
        id=str(uuid.uuid4()),
        name="Other Another",
        cpf="123.456.789-09",
        password=crypt_context.hash("Testzing7!"),
        accounts=[],
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user


@pytest.fixture()
def account_on_db(db_session, user_on_db):
    account = AccountModel(
        id=uuid.uuid4(),
        name="Testing Account",
        balance=300.00,
        user_id=user_on_db.id,
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account


@pytest.fixture()
def another_account_on_db(db_session, user_on_db):
    account = AccountModel(
        id=uuid.uuid4(),
        name="Antoher Testing",
        balance=300.00,
        user_id=user_on_db.id,
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account


@pytest.fixture()
def account_on_db_different_user(db_session, another_user_on_db):
    account = AccountModel(
        id=uuid.uuid4(),
        name="Diff Testing",
        balance=300.00,
        user_id=another_user_on_db.id,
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


# auth


@pytest.fixture()
def auth_headers(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    return {"Authorization": f"Bearer {token}"}


# app fixtures


@pytest.fixture()
def test_app(monkeypatch):
    redis_mock = MagicMock()

    # Rate limiter
    redis_mock.eval = AsyncMock(return_value=[1, 60])

    # Redis health check
    redis_mock.ping = AsyncMock(return_value=True)

    # Redis connection shutdown
    redis_mock.aclose = AsyncMock(return_value=None)

    monkeypatch.setattr(
        "app.core.lifespan.create_redis_client",
        lambda: redis_mock,
    )

    application = create_app()

    yield application


@pytest.fixture()
def client(test_app):
    with TestClient(test_app) as test_client:
        yield test_client


# Dependency override fixture


@pytest.fixture()
def override_db(test_app):
    test_app.dependency_overrides.clear()

    yield

    test_app.dependency_overrides.clear()
