import pytest
import uuid
from fastapi.exceptions import HTTPException
from passlib.context import CryptContext
from app.schemas.accounts import AccountCreate, Account, AccountOutput
from app.db.models import Account as AccountModel
from app.use_cases.accounts import AccountUseCases
from app.repository.accounts import AccountRepository

crypt_context = CryptContext(schemes=['sha256_crypt'])

def test_create_account(db_session, user_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = AccountCreate(
        name="Testing",
        balance=300,
        user_id=user_on_db.id,
    )

    uc.create(account_base=account)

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


def test_account_deposit(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    uc.deposit(account=account_on_db, ammount=300)

    account_updated = db_session.query(AccountModel).filter_by(id=account_on_db.id).first()

    assert account_updated is not None
    assert account_updated.id == account_on_db.id
    assert account_updated.user_id == account_on_db.user_id
    assert account_updated.balance == 600

def test_account_deposit_invalid_ammount(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(HTTPException):
        uc.deposit(account=account_on_db, ammount=0)
    
    with pytest.raises(HTTPException):
        uc.deposit(account=account_on_db, ammount=-300)

def test_account_deposit_invalid_account(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = Account(
        id=uuid.uuid4(),
        name="Error Perror",
        balance=999.99,
        user_id=uuid.uuid4()
    )

    with pytest.raises(HTTPException):
        uc.deposit(account=account, ammount=300)

def test_account_withdrawl(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    uc.withdrawal(account=account_on_db, ammount=300)
    account_updated = db_session.query(AccountModel).filter_by(id=account_on_db.id).first()

    assert account_updated is not None
    assert account_updated.id == account_on_db.id
    assert account_updated.balance == 0

def test_account_withdrawl_invalid(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(HTTPException):
        uc.withdrawal(account=account_on_db, ammount=0)
    
    with pytest.raises(HTTPException):
        uc.withdrawal(account=account_on_db, ammount=-300)

def test_account_withdrawl_invalid_account(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = Account(
        id=uuid.uuid4(),
        name="Error Perror",
        balance=999.99,
        user_id=uuid.uuid4()
    )

    with pytest.raises(HTTPException):
        uc.withdrawal(account=account, ammount=300)

def test_account_withdrawl_invalid_balence(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    with pytest.raises(HTTPException):
        uc.withdrawal(account=account_on_db, ammount=500)
    

def test_account_balance_check(db_session, account_on_db):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    balance = uc.check_balance(account=account_on_db)

    assert balance == 300

def test_account_balance_check_invalid_account(db_session):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = Account(
        id=uuid.uuid4(),
        name="Testing",
        balance=300,
        user_id=uuid.uuid4(),
    )

    with pytest.raises(HTTPException):
        uc.check_balance(account=account)