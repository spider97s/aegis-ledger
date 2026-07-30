import pytest
from passlib.context import CryptContext
from app.schemas.user import User, UserCreate 
from app.db.models import User as UserModel
from app.use_cases.user import UserUseCases
from app.repository.user import UserRepository

crypt_context = CryptContext(schemes=['sha256_crypt'])

def test_create_user(db_session):
    rep = UserRepository(db_session=db_session)
    user = UserCreate(
        name="Testing",
        cpf="529.982.247-25",
        password="Testing1!"
    )

    uc = UserUseCases(repository=rep)
    uc.create(user_base=user)

    user_on_db = db_session.query(UserModel).first()
    assert user_on_db is not None
    assert user_on_db.name == user.name
    assert crypt_context.verify(user.password, user_on_db.password)