from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from app.auth import deps
from app.exceptions.auth import (
    AuthenticatedUserNotFoundError,
    ExpiredTokenError,
    InvalidAccessTokenError,
)
from app.exceptions.infrastructure import DatabaseUnavailableError
from app.exceptions.user import UserNotFoundError


def test_get_current_user_success(db_session, user_on_db, monkeypatch):
    mock_decode = MagicMock(return_value={"sub": str(user_on_db.id)})
    mock_repository = MagicMock()
    mock_repository.get_user_by_id.return_value = user_on_db

    monkeypatch.setattr(deps, "decode_access_token", mock_decode)
    monkeypatch.setattr(deps, "UserRepository", lambda db_session: mock_repository)

    result = deps.get_current_user(token="valid-token", db_session=db_session)

    assert result == user_on_db
    mock_decode.assert_called_once_with("valid-token")
    mock_repository.get_user_by_id.assert_called_once_with(
        user_id=UUID(str(user_on_db.id))
    )


def test_get_current_user_without_sub(db_session, monkeypatch):
    monkeypatch.setattr(deps, "decode_access_token", MagicMock(return_value={}))

    with pytest.raises(InvalidAccessTokenError) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.message == "Credenciais inválidas."


def test_get_current_user_with_empty_sub(db_session, monkeypatch):
    monkeypatch.setattr(
        deps, "decode_access_token", MagicMock(return_value={"sub": ""})
    )

    with pytest.raises(InvalidAccessTokenError) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.message == "Credenciais inválidas."


def test_get_current_user_not_found(db_session, monkeypatch):
    user_id = uuid4()

    mock_repository = MagicMock()
    mock_repository.get_user_by_id.side_effect = UserNotFoundError()

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": str(user_id)}),
    )
    monkeypatch.setattr(deps, "UserRepository", lambda db_session: mock_repository)

    with pytest.raises(AuthenticatedUserNotFoundError) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.message == "Credenciais inválidas."

    mock_repository.get_user_by_id.assert_called_once_with(user_id=user_id)


def test_get_current_user_invalid_token(db_session, monkeypatch):
    expected_exception = InvalidTokenError("Token inválido")

    monkeypatch.setattr(
        deps, "decode_access_token", MagicMock(side_effect=expected_exception)
    )

    with pytest.raises(InvalidAccessTokenError) as exc:
        deps.get_current_user("invalid-token", db_session)

    assert exc.value.__cause__ is expected_exception
    assert exc.value.code == "INVALID_ACCESS_TOKEN"


def test_get_current_user_expired_token(db_session, monkeypatch):
    driver_error = ExpiredSignatureError("expired")
    monkeypatch.setattr(
        deps, "decode_access_token", MagicMock(side_effect=driver_error)
    )
    with pytest.raises(ExpiredTokenError) as exc:
        deps.get_current_user("expired-token", db_session)
    assert exc.value.__cause__ is driver_error
    assert exc.value.message == "Credenciais inválidas."


def test_get_current_user_invalid_uuid(db_session, monkeypatch):
    monkeypatch.setattr(
        deps, "decode_access_token", MagicMock(return_value={"sub": "not-a-uuid"})
    )
    with pytest.raises(InvalidAccessTokenError) as exc:
        deps.get_current_user("valid-token", db_session)
    assert isinstance(exc.value.__cause__, ValueError)


def test_get_current_user_unexpected_exception(db_session, monkeypatch):
    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(side_effect=RuntimeError("Unexpected error")),
    )

    with pytest.raises(RuntimeError, match="Unexpected error"):
        deps.get_current_user("invalid-token", db_session)


def test_get_current_user_repository_exception(db_session, monkeypatch):
    user_id = uuid4()

    mock_repository = MagicMock()
    mock_repository.get_user_by_id.side_effect = RuntimeError("Database error")

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": str(user_id)}),
    )
    monkeypatch.setattr(deps, "UserRepository", lambda db_session: mock_repository)

    with pytest.raises(RuntimeError, match="Database error"):
        deps.get_current_user("valid-token", db_session)

    mock_repository.get_user_by_id.assert_called_once_with(user_id=user_id)


def test_get_current_user_repository_initialization_exception(db_session, monkeypatch):
    user_id = uuid4()

    def raise_exception(db_session):
        raise RuntimeError("Repository initialization failed")

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": str(user_id)}),
    )
    monkeypatch.setattr(deps, "UserRepository", raise_exception)

    with pytest.raises(RuntimeError, match="Repository initialization failed"):
        deps.get_current_user("valid-token", db_session)


def test_get_current_user_repository_application_exception(db_session, monkeypatch):
    user_id = uuid4()

    expected_exception = DatabaseUnavailableError()

    mock_repository = MagicMock()
    mock_repository.get_user_by_id.side_effect = expected_exception

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": str(user_id)}),
    )
    monkeypatch.setattr(
        deps,
        "UserRepository",
        lambda db_session: mock_repository,
    )

    with pytest.raises(DatabaseUnavailableError) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value is expected_exception
    assert exc.value.code == "DATABASE_UNAVAILABLE"

    mock_repository.get_user_by_id.assert_called_once_with(user_id=user_id)
