import pytest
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