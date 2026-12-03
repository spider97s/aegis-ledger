from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException, status

from app.auth import deps

def test_get_current_user_success(db_session, user_on_db, monkeypatch):
    mock_decode = MagicMock(return_value={"sub": str(user_on_db.id)})
    mock_repository = MagicMock()
    mock_repository.get_user_by_id.return_value = user_on_db

    monkeypatch.setattr(deps, "decode_access_token", mock_decode)
    monkeypatch.setattr(
        deps,
        "UserRepository",
        lambda db_session: mock_repository
    )

    result = deps.get_current_user(
        token="valid-token",
        db_session=db_session
    )

    assert result == user_on_db
    mock_decode.assert_called_once_with("valid-token")
    mock_repository.get_user_by_id.assert_called_once_with(
        str(user_on_db.id)
    )


def test_get_current_user_without_sub(db_session, monkeypatch):
    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={})
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "Token inválido"


def test_get_current_user_with_empty_sub(db_session, monkeypatch):
    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": ""})
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "Token inválido"


def test_get_current_user_not_found(db_session, monkeypatch):
    mock_repository = MagicMock()
    mock_repository.get_user_by_id.return_value = None

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": "user-id"})
    )
    monkeypatch.setattr(
        deps,
        "UserRepository",
        lambda db_session: mock_repository
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "User not found"


def test_get_current_user_http_exception(db_session, monkeypatch):
    expected_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido"
    )

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(side_effect=expected_exception)
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("invalid-token", db_session)

    assert exc.value is expected_exception


def test_get_current_user_unexpected_exception(db_session, monkeypatch):
    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(side_effect=RuntimeError("Unexpected error"))
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("invalid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "Token inválido"


def test_get_current_user_repository_exception(db_session, monkeypatch):
    mock_repository = MagicMock()
    mock_repository.get_user_by_id.side_effect = RuntimeError(
        "Database error"
    )

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": "user-id"})
    )
    monkeypatch.setattr(
        deps,
        "UserRepository",
        lambda db_session: mock_repository
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "Token inválido"


def test_get_current_user_repository_initialization_exception(
    db_session,
    monkeypatch
):
    def raise_exception(db_session):
        raise RuntimeError("Repository initialization failed")

    monkeypatch.setattr(
        deps,
        "decode_access_token",
        MagicMock(return_value={"sub": "user-id"})
    )
    monkeypatch.setattr(
        deps,
        "UserRepository",
        raise_exception
    )

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user("valid-token", db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.detail == "Token inválido"
