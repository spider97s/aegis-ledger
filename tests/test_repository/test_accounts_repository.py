import uuid
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.exceptions.account import (
    AccountAlreadyExistsError,
    AccountHasBalanceError,
    AccountNotFoundError,
)
from app.exceptions.infrastructure import DataIntegrityError
from app.repository.accounts import AccountRepository
from app.schemas.accounts import Account


def test_repository_accounts_account_already_exist(
    db_session, account_on_db, user_on_db
):
    rep = AccountRepository(db_session=db_session)

    acc = Account(
        id=account_on_db.id,
        name=account_on_db.name,
        balance=account_on_db.balance,
        user_id=user_on_db.id,
    )
    with pytest.raises(AccountAlreadyExistsError):
        rep.create(account=acc, user_id=user_on_db.id)


def test_repository_accounts_integrity_error(db_session, user_on_db, monkeypatch):
    rep = AccountRepository(db_session=db_session)

    account = Account(
        id=uuid.uuid4(), name="Testings", balance=300.0, user_id=user_on_db.id
    )

    # simula uma falha de integridade durante o commit
    integrity_error = IntegrityError(
        "INSERT INTO accounts", {}, Exception("duplicate key")
    )

    mock_commit = Mock(
        side_effect=integrity_error
    )  # faz o commit lançar um IntegrityError
    mock_rollback = Mock()

    monkeypatch.setattr(
        db_session, "commit", mock_commit
    )  # substitui temporariamente o commit real
    monkeypatch.setattr(db_session, "rollback", mock_rollback)

    with pytest.raises(DataIntegrityError) as exc:
        rep.create(account=account, user_id=user_on_db.id)

    assert exc.value.code == "DATA_INTEGRITY_ERROR"

    mock_commit.assert_called_once()
    mock_rollback.assert_called_once()


def test_repository_accounts_check_balance_account_not_found(db_session, monkeypatch):
    rep = AccountRepository(db_session=db_session)

    monkeypatch.setattr(rep, "get_by_id", lambda account_id: None)

    with pytest.raises(AccountNotFoundError) as exc:
        rep.check_balance(account_id=uuid.uuid4())

    assert exc.value.code == "ACCOUNT_NOT_FOUND"


def test_repository_accounts_update_name_account_not_found(db_session, monkeypatch):
    rep = AccountRepository(db_session=db_session)

    monkeypatch.setattr(rep, "get_by_id", lambda account_id: None)

    with pytest.raises(AccountNotFoundError) as exc:
        rep.update_name(account_id=uuid.uuid4(), name="Nova conta")

    assert exc.value.code == "ACCOUNT_NOT_FOUND"


def test_repository_account_delete_account_with_balance(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)

    with pytest.raises(AccountHasBalanceError) as exc:
        rep.delete_account(account_id=account_on_db.id)

    assert exc.value.code == "ACCOUNT_HAS_BALANCE"


def test_repository_accounts_known_unique_constraint(
    db_session, user_on_db, monkeypatch
):
    from types import SimpleNamespace

    class DuplicateKeyError(Exception):
        pgcode = "23505"
        diag = SimpleNamespace(constraint_name="accounts_pkey")

    rep = AccountRepository(db_session=db_session)
    account = Account(
        id=uuid.uuid4(),
        name="Testing",
        balance=300,
        user_id=user_on_db.id,
    )
    commit = Mock(
        side_effect=IntegrityError("INSERT INTO accounts", {}, DuplicateKeyError())
    )
    rollback = Mock()
    monkeypatch.setattr(db_session, "commit", commit)
    monkeypatch.setattr(db_session, "rollback", rollback)

    with pytest.raises(AccountAlreadyExistsError) as exc:
        rep.create(account=account, user_id=user_on_db.id)

    assert isinstance(exc.value.__cause__, IntegrityError)
    commit.assert_called_once()
    rollback.assert_called_once()
