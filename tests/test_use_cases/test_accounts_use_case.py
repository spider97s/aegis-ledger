import uuid

import pytest

from app.db.models import Account as AccountModel
from app.exceptions.account import AccountNotFoundError, AccountOwnershipError
from app.repository.accounts import AccountRepository
from app.repository.transaction import TransactionRepository
from app.schemas.accounts import AccountCreate
from app.use_cases.accounts import AccountUseCases
from app.use_cases.transaction import TransactionUseCase


def test_create_account(db_session, user_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = AccountCreate(
        name="Testing",
        balance=300,
        user_id=user_on_db.id,
    )

    uc.create(account_base=account, user_id=user_on_db.id)

    account_on_db = db_session.query(AccountModel).first()

    assert account_on_db is not None
    assert account_on_db.name == account.name
    assert account_on_db.user_id == account.user_id


def test_create_account_invalid_user_id(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = AccountCreate(name="Testing", balance=300, user_id=uuid.uuid4())

    with pytest.raises(AccountOwnershipError):
        uc.create(account_base=account, user_id=uuid.uuid4())


def test_account_check_balance(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    balance = uc.check_balance(
        account_id=account_on_db.id, user_id=account_on_db.user_id
    )

    assert balance == account_on_db.balance


def test_account_check_balance_invalid(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountNotFoundError):
        uc.check_balance(account_id=uuid.uuid4(), user_id=uuid.uuid4())


def test_account_update_name(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    name = "Updated Name"

    account_on_db_updated = uc.update_name(
        account_id=account_on_db.id, name=name, user_id=account_on_db.user_id
    )

    assert account_on_db_updated.name == name
    assert account_on_db_updated.balance == account_on_db.balance
    assert account_on_db_updated.id == account_on_db.id


def test_account_update_name_invalid(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    name = "Updated Name"

    with pytest.raises(AccountNotFoundError):
        uc.update_name(account_id=uuid.uuid4(), name=name, user_id=uuid.uuid4())

    with pytest.raises(ValueError):
        uc.update_name(
            account_id=account_on_db.id,
            name="Error12%!Perror",
            user_id=account_on_db.user_id,
        )


def test_account_get(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = uc.get_account(account_id=account_on_db.id, user_id=account_on_db.user_id)

    assert account is not None
    assert account.id == account_on_db.id
    assert account.name == account_on_db.name
    assert account.balance == account_on_db.balance


def test_account_get_invalid(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountNotFoundError):
        uc.get_account(account_id=uuid.uuid4(), user_id=uuid.uuid4())


def test_account_delete_acc(db_session, account_on_db):
    trans_rep = TransactionRepository(db_session=db_session)
    trans_uc = TransactionUseCase(repository=trans_rep)

    trans_uc.withdraw(
        source_account_id=account_on_db.id,
        amount=300,
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )

    db_session.refresh(account_on_db)

    assert account_on_db.balance == 0

    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    uc.delete_account(account_id=account_on_db.id, user_id=account_on_db.user_id)

    acc = db_session.query(AccountModel).filter_by(id=account_on_db.id).first()

    assert acc is None


def test_account_delete_ac_invalid(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountOwnershipError):
        uc.delete_account(account_id=account_on_db.id, user_id=uuid.uuid4())


def test_account_update_name_diff_id(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountOwnershipError):
        uc.update_name(
            account_id=account_on_db.id,
            name="Spiggas Against All",
            user_id=uuid.uuid4(),
        )


def test_account_check_balance_diff_id(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountOwnershipError):
        uc.check_balance(account_id=account_on_db.id, user_id=uuid.uuid4())


def test_account_get_account_diff_id(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(AccountOwnershipError):
        uc.get_account(account_id=account_on_db.id, user_id=uuid.uuid4())
