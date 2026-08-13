import pytest
import uuid
from sqlalchemy import text
from passlib.context import CryptContext
from app.db.connection import Session, engine
from app.db.models import User as UserModel
from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel

crypt_context = CryptContext(schemes=['sha256_crypt'])

@pytest.fixture()
def db_session():
    session = Session()

    yield session

    session.close()

@pytest.fixture()
def user_on_db(db_session):
    user = UserModel(
        id = str(uuid.uuid4()),
        name="Testing",
        cpf="371.598.207-20",
        password=crypt_context.hash("Testing7!"),
        accounts=[]
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user

@pytest.fixture()
def account_on_db(db_session, user_on_db):
    account = AccountModel(
        id = uuid.uuid4(),
        name="Testing Account",
        balance=300.00,
        user_id=user_on_db.id
    )

    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    yield account

@pytest.fixture(autouse=True)
def clean_database():
    yield

    with engine.connect() as connection:
        connection.execute(
            text("""
                TRUNCATE TABLE transactions,
                         accounts,
                         users
                CASCADE
            """)
        )
        connection.commit()