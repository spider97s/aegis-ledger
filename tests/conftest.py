import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from passlib.context import CryptContext
from sqlalchemy import text
from sqlalchemy.orm import Session as SQLAlchemySession

from app.api.main import create_app
from app.auth.jwt import create_access_token
from app.db.connection import Session, engine
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.types.user_role import UserRole

from app.repository.transaction import TransactionRepository
from app.repository.idempotency import IdempotencyRepository
from app.use_cases.transaction import TransactionUseCase

crypt_context = CryptContext(schemes=["sha256_crypt"])


# db fixtures


@pytest.fixture()
def db_session(clean_database):
    session = Session()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def user_on_db(db_session):
    user = UserModel(
        id=uuid.uuid4(),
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
        id=uuid.uuid4(),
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
        name="Another Testing",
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
                TRUNCATE TABLE idempotency_keys,
                               transactions,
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


# idempotency


@pytest.fixture()
def idempotency_headers():
    return {"Idempotency-Key": str(uuid.uuid4())}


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


# admin


@pytest.fixture
def admin_on_db(db_session, user_on_db):
    admin = UserModel(
        id=uuid.uuid4(),
        name="Admin Testing",
        cpf="111.444.777-35",
        password=user_on_db.password,
        role=UserRole.ADMIN,
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    yield admin

    # A limpeza é realizada pela fixture clean_database.


@pytest.fixture
def admin_auth_headers(admin_on_db):
    token = create_access_token(user_id=admin_on_db.id)

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def regular_user_auth_headers(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_test_transaction_id(
    client,
    account_on_db,
    regular_user_auth_headers,
    idempotency_headers,
):
    account_id = str(account_on_db.id)

    response = client.post(
        f"/transaction/deposit/{account_id}",
        json={
            "source_account_id": account_id,
            "destination_account_id": None,
            "amount": "100.00",
        },
        headers={
            **regular_user_auth_headers,
            **idempotency_headers,
        },
    )

    assert response.status_code == 200, response.text

    return response.json()["id"]

@pytest.fixture
def mocked_transaction_use_case():
    session = MagicMock(spec=SQLAlchemySession)

    transaction_repository = MagicMock(
        spec=TransactionRepository
    )
    transaction_repository.db_session = session

    idempotency_repository = MagicMock(
        spec=IdempotencyRepository
    )
    idempotency_repository.db_session = session

    use_case = TransactionUseCase(
        repository=transaction_repository,
        idempotency_repository=idempotency_repository,
    )

    return (
        use_case,
        session,
        transaction_repository,
        idempotency_repository,
    )