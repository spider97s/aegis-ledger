import pytest
import uuid
from fastapi.exceptions import HTTPException

from app.schemas.accounts import AccountCreate, Account, AccountOutput
from app.db.models import Account as AccountModel
from app.use_cases.accounts import AccountUseCases
from app.repository.accounts import AccountRepository


def test_create_account(db_session, user_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = AccountCreate(
        name="Testing",
        balance=300,
        user_id=user_on_db.id,
    )

    acc = uc.create(account_base=account)

    account_on_db = db_session.query(AccountModel).first()

    assert account_on_db is not None
    assert account_on_db.name == account.name
    assert account_on_db.user_id == account.user_id

def test_create_account_invalid_userid(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = AccountCreate(
        name="Testing",
        balance=300,
        user_id=uuid.uuid4()
    )

    with pytest.raises(HTTPException):
        uc.create(account_base=account)

def test_account_check_balance(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    balance = uc.check_balance(account_id=account_on_db.id)

    assert balance == account_on_db.balance

def test_account_check_balance_invalid(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(HTTPException):
        uc.check_balance(account_id=uuid.uuid4())

def test_account_update_name(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    name = "Updated Name"

    account_on_db_updated = uc.update_name(account_id=account_on_db.id, name=name)

    assert account_on_db_updated.name == name
    assert account_on_db_updated.balance == account_on_db.balance
    assert account_on_db_updated.id == account_on_db.id

def test_account_update_name_invalid(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    name = "Updated Name"

    with pytest.raises(HTTPException):
        account_on_db_updated = uc.update_name(account_id=uuid.uuid4(), name=name)

    with pytest.raises(ValueError):
        account_on_db_updated = uc.update_name(account_id=account_on_db.id, name="Error12%!Perror")

def test_account_get(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = uc.get_account_id(account_id=account_on_db.id)

    assert account is not None 
    assert account.id == account_on_db.id
    assert account.name == account_on_db.name
    assert account.balance == account_on_db.balance

def test_account_get_invalid(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(HTTPException):
        account = uc.get_account_id(account_id=uuid.uuid4())
