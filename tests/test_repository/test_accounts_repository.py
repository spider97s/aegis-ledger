import uuid
from unittest.mock import Mock

import pytest
from fastapi import status
from fastapi.exceptions import HTTPException
from sqlalchemy.exc import IntegrityError

from app.repository.accounts import AccountRepository
from app.schemas.accounts import Account


def test_repository_accounts_account_already_exist(db_session, account_on_db, user_on_db):
    rep = AccountRepository(db_session=db_session)

    acc = Account(
        id=account_on_db.id,
        name=account_on_db.name,
        balance=account_on_db.balance,
        user_id=account_on_db.id
    )
    with pytest.raises(HTTPException):
        rep.create(
            account=acc,
            user_id=user_on_db.id
        )

def test_repository_accounts_integrity_error(
    db_session,
    user_on_db,
    monkeypatch
):
    rep = AccountRepository(db_session=db_session)

    account = Account(
        id=uuid.uuid4(),
        name="Testings",
        balance=300.0,
        user_id=user_on_db.id
    )

    # simula uma falha de integridade durante o commit
    integrity_error = IntegrityError(
        "INSERT INTO accounts",
        {},
        Exception("duplicate key")
    )

    mock_commit = Mock(side_effect=integrity_error) # faz o commit lançar um IntegrityError
    mock_rollback = Mock()

    monkeypatch.setattr(db_session, "commit", mock_commit) # substitui temporariamente o commit real
    monkeypatch.setattr(db_session, "rollback", mock_rollback)

    with pytest.raises(HTTPException) as exc:
        rep.create(
            account=account,
            user_id=user_on_db.id
        )

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    assert exc.value.detail == "Conta já existe"

    mock_commit.assert_called_once()
    mock_rollback.assert_called_once()


def test_repository_accounts_check_balance_account_not_found(
    db_session,
    monkeypatch
):
    rep = AccountRepository(db_session=db_session)

    monkeypatch.setattr(
        rep,
        "get_by_id",
        lambda account_id: None
    )

    with pytest.raises(HTTPException) as exc:
        rep.check_balance(account_id=uuid.uuid4())

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    
def test_repository_accounts_update_name_account_not_found(
    db_session,
    monkeypatch
):
    rep = AccountRepository(db_session=db_session)

    monkeypatch.setattr(
        rep,
        "get_by_id",
        lambda account_id: None
    )

    with pytest.raises(HTTPException) as exc:
        rep.update_name(
            account_id=uuid.uuid4(),
            name="Nova conta"
        )

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND

def test_repository_account_delete_account_with_balance(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)

    with pytest.raises(HTTPException) as exc:
        rep.delete_account(
            account_id=account_on_db.id
        )

    assert exc.value.status_code == status.HTTP_409_CONFLICT