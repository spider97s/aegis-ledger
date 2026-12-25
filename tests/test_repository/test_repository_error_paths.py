from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from passlib.hash import sha256_crypt
from sqlalchemy.exc import IntegrityError, TimeoutError
from sqlalchemy.orm import Session

from app.exceptions.account import AccountOwnershipError
from app.exceptions.infrastructure import DatabaseTimeoutError, DataIntegrityError
from app.exceptions.user import (
    UserAlreadyExistsError,
    UserHasActiveAccountsError,
    UserNotFoundError,
)
from app.repository.accounts import AccountRepository
from app.repository.user import UserRepository
from app.schemas.accounts import Account
from app.schemas.user import User


@pytest.fixture
def mock_session():
    session = MagicMock(spec=Session)
    session.query.return_value.filter_by.return_value.first.return_value = None
    session.scalar.return_value = False
    return session


@pytest.fixture
def account_data():
    return Account(
        id=uuid4(),
        name="Testing Account",
        balance=Decimal("100.00"),
        user_id=uuid4(),
    )


@pytest.fixture
def user_data():
    return User(
        id=uuid4(),
        name="Testing User",
        cpf="529.982.247-25",
        password=sha256_crypt.using(salt="TestingSalt").hash("Testing7!"),
        accounts=[],
    )


def postgres_integrity_error(sqlstate: str, constraint: str) -> IntegrityError:
    """Representa os metadados reais do driver PostgreSQL, sem executar SQL."""

    class DriverError(Exception):
        pass

    original = DriverError("Database constraint violation")
    original.pgcode = sqlstate
    original.diag = SimpleNamespace(constraint_name=constraint)

    return IntegrityError("SQL statement", {}, original)


def assert_rolled_back(session):
    session.commit.assert_called_once_with()
    session.rollback.assert_called_once_with()
    session.refresh.assert_not_called()


def test_create_account_rejects_nonexistent_user(mock_session, account_data):
    repo = AccountRepository(mock_session)

    with pytest.raises(UserNotFoundError) as exc:
        repo.create(account=account_data, user_id=account_data.user_id)

    assert exc.value.code == "USER_NOT_FOUND"
    mock_session.query.return_value.filter_by.assert_called_once_with(
        id=account_data.user_id
    )
    mock_session.add.assert_not_called()
    mock_session.commit.assert_not_called()
    mock_session.refresh.assert_not_called()


def test_create_account_rejects_mismatched_owner(mock_session, account_data):
    requested_owner = uuid4()
    mock_session.query.return_value.filter_by.return_value.first.return_value = (
        SimpleNamespace(id=requested_owner)
    )
    repo = AccountRepository(mock_session)

    with pytest.raises(AccountOwnershipError) as exc:
        repo.create(account=account_data, user_id=requested_owner)

    assert exc.value.code == "ACCOUNT_OWNERSHIP_REQUIRED"
    mock_session.query.assert_called_once()
    mock_session.add.assert_not_called()
    mock_session.commit.assert_not_called()
    mock_session.refresh.assert_not_called()


def test_create_account_rolls_back_on_database_timeout(mock_session, account_data):
    # Primeira consulta encontra o usuário; segunda não encontra conta duplicada.
    mock_session.query.return_value.filter_by.return_value.first.side_effect = [
        SimpleNamespace(id=account_data.user_id),
        None,
    ]
    driver_error = TimeoutError("pool exhausted")
    mock_session.commit.side_effect = driver_error
    repo = AccountRepository(mock_session)

    with pytest.raises(DatabaseTimeoutError) as exc:
        repo.create(account=account_data, user_id=account_data.user_id)

    assert exc.value.code == "DATABASE_TIMEOUT"
    assert exc.value.__cause__ is driver_error
    mock_session.add.assert_called_once()
    assert_rolled_back(mock_session)


def test_update_account_rolls_back_on_database_timeout(mock_session, account_data):
    account = SimpleNamespace(
        id=account_data.id,
        user_id=account_data.user_id,
        name=account_data.name,
        balance=account_data.balance,
    )
    mock_session.query.return_value.filter_by.return_value.first.return_value = account
    driver_error = TimeoutError("pool exhausted")
    mock_session.commit.side_effect = driver_error
    repo = AccountRepository(mock_session)

    with pytest.raises(DatabaseTimeoutError) as exc:
        repo.update_name(account_id=account_data.id, name="Updated Account")

    assert exc.value.code == "DATABASE_TIMEOUT"
    assert exc.value.__cause__ is driver_error
    mock_session.add.assert_called_once_with(account)
    assert_rolled_back(mock_session)


def test_delete_account_rolls_back_on_database_timeout(mock_session, account_data):
    account = SimpleNamespace(id=account_data.id, balance=Decimal("0.00"))
    mock_session.query.return_value.filter_by.return_value.first.return_value = account
    driver_error = TimeoutError("pool exhausted")
    mock_session.commit.side_effect = driver_error
    repo = AccountRepository(mock_session)

    with pytest.raises(DatabaseTimeoutError) as exc:
        repo.delete_account(account_id=account_data.id)

    assert exc.value.code == "DATABASE_TIMEOUT"
    assert exc.value.__cause__ is driver_error
    mock_session.delete.assert_called_once_with(account)
    assert_rolled_back(mock_session)


@pytest.mark.parametrize("constraint", ["users_pkey", "users_id_key", "uq_users_id"])
def test_create_user_duplicate_id_rolls_back(mock_session, user_data, constraint):
    driver_error = postgres_integrity_error("23505", constraint)
    mock_session.commit.side_effect = driver_error
    repo = UserRepository(mock_session)

    with pytest.raises(UserAlreadyExistsError) as exc:
        repo.create(user_data)

    assert exc.value.code == "USER_ALREADY_EXISTS"
    assert exc.value.__cause__ is driver_error
    mock_session.add.assert_called_once()
    assert_rolled_back(mock_session)


@pytest.mark.parametrize(
    "constraint", ["accounts_user_id_fkey", "fk_accounts_user_id_users"]
)
def test_delete_user_rolls_back_on_concurrent_account_creation(
    mock_session, constraint
):
    user_id = uuid4()
    user = SimpleNamespace(id=user_id)
    mock_session.query.return_value.filter_by.return_value.first.return_value = user
    # A consulta prévia não encontra contas; a FK falha no momento do commit.
    mock_session.scalar.return_value = False
    driver_error = postgres_integrity_error("23503", constraint)
    mock_session.commit.side_effect = driver_error
    repo = UserRepository(mock_session)

    with pytest.raises(UserHasActiveAccountsError) as exc:
        repo.delete(user_id)

    assert exc.value.code == "USER_HAS_ACTIVE_ACCOUNTS"
    assert exc.value.__cause__ is driver_error
    mock_session.scalar.assert_called_once()
    mock_session.delete.assert_called_once_with(user)
    assert_rolled_back(mock_session)


def test_delete_user_unknown_fk_is_generic_integrity_error(mock_session):
    user_id = uuid4()
    user = SimpleNamespace(id=user_id)
    mock_session.query.return_value.filter_by.return_value.first.return_value = user
    driver_error = postgres_integrity_error("23503", "unknown_user_fk")
    mock_session.commit.side_effect = driver_error
    repo = UserRepository(mock_session)

    with pytest.raises(DataIntegrityError) as exc:
        repo.delete(user_id)

    assert exc.value.code == "DATA_INTEGRITY_ERROR"
    assert exc.value.__cause__ is driver_error
    mock_session.delete.assert_called_once_with(user)
    assert_rolled_back(mock_session)


def test_delete_user_database_timeout_rolls_back(mock_session):
    user_id = uuid4()
    user = SimpleNamespace(id=user_id)
    mock_session.query.return_value.filter_by.return_value.first.return_value = user
    driver_error = TimeoutError("pool exhausted")
    mock_session.commit.side_effect = driver_error
    repo = UserRepository(mock_session)

    with pytest.raises(DatabaseTimeoutError) as exc:
        repo.delete(user_id)

    assert exc.value.code == "DATABASE_TIMEOUT"
    assert exc.value.__cause__ is driver_error
    mock_session.delete.assert_called_once_with(user)
    assert_rolled_back(mock_session)
