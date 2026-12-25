from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError, TimeoutError
from sqlalchemy.orm import Session

from app.exceptions.auth import InvalidCredentialsError
from app.exceptions.infrastructure import DatabaseTimeoutError, DataIntegrityError
from app.exceptions.user import CPFAlreadyRegisteredError
from app.repository.user import UserRepository
from app.schemas.user import User


@pytest.fixture
def user_data():
    crypt_context = CryptContext(schemes=["sha256_crypt"])
    return User(
        id=uuid4(),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing7!"),
        accounts=[],
    )


@pytest.fixture
def session():
    session = MagicMock(spec=Session)
    session.query.return_value.filter_by.return_value.first.return_value = None
    return session


def test_user_repository_known_cpf_constraint(session, user_data):
    class DuplicateKeyError(Exception):
        pgcode = "23505"
        diag = SimpleNamespace(constraint_name="users_cpf_key")

    original = IntegrityError("INSERT", {}, DuplicateKeyError())
    session.commit.side_effect = original
    repo = UserRepository(session)

    with pytest.raises(CPFAlreadyRegisteredError) as exc:
        repo.create(user_data)

    assert exc.value.__cause__ is original
    session.rollback.assert_called_once()
    session.refresh.assert_not_called()


def test_user_repository_unknown_integrity_is_not_duplicate(session, user_data):
    original = IntegrityError("INSERT", {}, Exception("driver failure"))
    session.commit.side_effect = original

    with pytest.raises(DataIntegrityError) as exc:
        UserRepository(session).create(user_data)

    assert exc.value.__cause__ is original
    session.rollback.assert_called_once()


def test_user_repository_commit_timeout(session, user_data):
    original = TimeoutError("pool exhausted")
    session.commit.side_effect = original

    with pytest.raises(DatabaseTimeoutError) as exc:
        UserRepository(session).create(user_data)

    assert exc.value.__cause__ is original
    session.rollback.assert_called_once()


def test_missing_cpf_and_wrong_password_are_same_error(session, user_data):
    repo = UserRepository(session)

    with pytest.raises(InvalidCredentialsError) as missing:
        repo.login(user_data.cpf, "WrongPassword7!")

    query = session.query.return_value.filter_by.return_value
    query.first.return_value = SimpleNamespace(password=user_data.password)
    with pytest.raises(InvalidCredentialsError) as wrong:
        repo.login(user_data.cpf, "WrongPassword7!")

    assert missing.value.code == wrong.value.code
    assert missing.value.message == wrong.value.message
