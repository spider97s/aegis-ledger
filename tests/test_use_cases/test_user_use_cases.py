import uuid

import pytest
from passlib.context import CryptContext

from app.db.models import User as UserModel
from app.exceptions.auth import InvalidCredentialsError
from app.exceptions.user import (
    CPFAlreadyRegisteredError,
    UserHasActiveAccountsError,
    UserNotFoundError,
)
from app.repository.user import UserRepository
from app.schemas.user import UserCreate
from app.use_cases.user import UserUseCases

crypt_context = CryptContext(schemes=["sha256_crypt"])


def test_create_user(db_session):
    rep = UserRepository(db_session=db_session)
    user = UserCreate(name="Testing", cpf="529.982.247-25", password="Testing1!")

    uc = UserUseCases(repository=rep)
    uc.create(user_base=user)

    user_on_db = db_session.query(UserModel).first()
    assert user_on_db is not None
    assert user_on_db.name == user.name
    assert crypt_context.verify(user.password, user_on_db.password)


def test_create_user_already_exists(db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user_on_db = UserModel(
        id=str(uuid.uuid4()),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing1!"),
        accounts=[],
    )

    db_session.add(user_on_db)
    db_session.commit()

    user = UserCreate(name="Testing", cpf="529.982.247-25", password="Testing1!")

    with pytest.raises(CPFAlreadyRegisteredError):
        uc.create(user_base=user)

    db_session.delete(user_on_db)
    db_session.commit()


def test_user_login(db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user_on_db = UserModel(
        id=str(uuid.uuid4()),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing1!"),
        accounts=[],
    )

    db_session.add(user_on_db)
    db_session.commit()

    lg = uc.login(cpf=user_on_db.cpf, password="Testing1!")

    assert lg.name == user_on_db.name
    assert lg.cpf == user_on_db.cpf


def test_user_login_invalid_cpf(db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user_on_db = UserModel(
        id=str(uuid.uuid4()),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing1!"),
        accounts=[],
    )

    db_session.add(user_on_db)
    db_session.commit()

    with pytest.raises(InvalidCredentialsError):
        uc.login(cpf="102.562.321-45", password="Testing1!")


def test_user_login_invalid_password(db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user_on_db = UserModel(
        id=str(uuid.uuid4()),
        name="Testing",
        cpf="529.982.247-25",
        password=crypt_context.hash("Testing1!"),
        accounts=[],
    )

    db_session.add(user_on_db)
    db_session.commit()

    with pytest.raises(InvalidCredentialsError):
        uc.login(cpf=user_on_db.cpf, password="asap213!")


def test_user_get_user(db_session, user_on_db):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.get_user(user_id=user_on_db.id)

    assert user is not None
    assert user.name == user_on_db.name
    assert user.cpf == user_on_db.cpf


def test_user_get_user_invalid(db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    with pytest.raises(UserNotFoundError):
        uc.get_user(user_id=uuid.uuid4())


def test_user_delete_user(db_session, user_on_db):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user_id = user_on_db.id

    uc.delete_user(user_id=user_on_db.id)

    user = db_session.query(UserModel).filter_by(id=user_id).first()

    assert user is None


def test_user_delete_user_invalid(db_session, user_on_db, account_on_db):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    with pytest.raises(UserHasActiveAccountsError):
        uc.delete_user(user_id=user_on_db.id)

    with pytest.raises(UserNotFoundError):
        uc.delete_user(user_id=uuid.uuid4())


def test_user_get_user_detailed(user_on_db, account_on_db, db_session):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.get_user(user_id=user_on_db.id)

    assert user is not None
    assert user.cpf == user_on_db.cpf

    assert user.accounts[0].name == account_on_db.name
    assert user.accounts[0].balance == account_on_db.balance
    assert user.accounts[0].id == account_on_db.id
