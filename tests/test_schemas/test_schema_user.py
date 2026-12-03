import uuid

import pytest

from app.schemas.user import (
    User,
    UserCreate,
    UserLogin,
    UserLoginOutput,
    UserOutput,
    UserOutputDetail,
)


def test_schema_user_create():
    user = UserCreate(
        name="Testing",
        cpf="529.982.247-25",
        password="Testing1!",
    )

    assert user.model_dump() == {
        "name": "Testing",
        "cpf": "529.982.247-25",
        "password": user.password,
    }


def test_schema_user_create_invalid():
    with pytest.raises(ValueError):
        UserCreate(
            name="tt",
            cpf="529.982.247-25",
            password="Testing1!",
        )

    with pytest.raises(ValueError):
        UserCreate(
            name="tt",
            cpf="00005",
            password="Testing1!",
        )

    with pytest.raises(ValueError):
        UserCreate(
            name="tt",
            cpf="00005",
            password="error!",
        )

    with pytest.raises(ValueError):
        UserCreate(
            name="tt",
            cpf="529.982.247-25",
            password="Testing1!",
        )


def test_schema_user():
    user = User(
        id=uuid.uuid4(),
        name="Testing",
        cpf="529.982.247-25",
        password="Testing1!",
        accounts=None,
    )

    assert user.model_dump() == {
        "id": user.id,
        "name": "Testing",
        "cpf": "529.982.247-25",
        "password": "Testing1!",
        "accounts": None,
    }


def test_schema_user_invalid():
    with pytest.raises(ValueError):
        User(
            id=1,
            name="Testing",
            cpf="529.982.247-25",
            password="Testing1!",
            accounts=None,
        )
    with pytest.raises(ValueError):
        User(
            id=uuid.uuid4(),
            name="tt",
            cpf="529.982.247-25",
            password="Testing1!",
            accounts=None,
        )
    with pytest.raises(ValueError):
        User(
            id=uuid.uuid4(),
            name="testing",
            cpf="00",
            password="Testing1!",
            accounts=None,
        )

    with pytest.raises(ValueError):
        User(
            id=uuid.uuid4(),
            name="testing",
            cpf="529.982.247-25",
            password="tt",
            accounts=None,
        )

    with pytest.raises(ValueError):
        User(
            id=uuid.uuid4(),
            name="testing",
            cpf="529.982.247-25",
            password="Testing1!",
            accounts=10,
        )


def test_schema_user_output():
    user = UserOutput(id=uuid.uuid4(), name="Testing", cpf="529.982.247-25")

    assert user.model_dump() == {
        "id": user.id,
        "name": "Testing",
        "cpf": "529.982.247-25",
    }


def test_schema_user_output_invalid():
    with pytest.raises(ValueError):
        UserOutput(id=1, name="Testing", cpf="529.982.247-25")

    with pytest.raises(ValueError):
        UserOutput(id=uuid.uuid4(), name="tt", cpf="529.982.247-25")

    with pytest.raises(ValueError):
        UserOutput(id="testing", name="Testing", cpf="00")


def test_user_output_detail():
    user = UserOutputDetail(
        id=uuid.uuid4(), name="Testing", cpf="529.982.247-25", accounts=None
    )

    assert user.model_dump() == {
        "id": user.id,
        "name": "Testing",
        "cpf": "529.982.247-25",
        "accounts": None,
    }


def test_schema_user_output_detail_invalid():
    with pytest.raises(ValueError):
        UserOutputDetail(id=1, name="Testing", cpf="529.982.247-25", accounts=None)
    with pytest.raises(ValueError):
        UserOutputDetail(
            id=uuid.uuid4(), name="tt", cpf="529.982.247-25", accounts=None
        )
    with pytest.raises(ValueError):
        UserOutputDetail(id="testing", name="Testing", cpf="00", accounts=None)
    with pytest.raises(ValueError):
        UserOutputDetail(
            id=uuid.uuid4(), name="Testing", cpf="529.982.247-25", accounts=10
        )


def test_user_login_schema():
    user = UserLogin(cpf="529.982.247-25", password="Testing1!")

    assert user.model_dump() == {"cpf": "529.982.247-25", "password": "Testing1!"}


def test_user_login_schema_invalid():
    with pytest.raises(ValueError):
        UserLogin(cpf="ErrorPerror", password="Testing1!")

    with pytest.raises(ValueError):
        UserLogin(cpf="529.982.247-25", password="errr")


def test_user_login_output_schema(user_on_db):
    login_output = UserLoginOutput(
        message=f"Login realizada com sucesso, seja bem vindo {user_on_db.name}",
        user=UserOutput(id=user_on_db.id, name=user_on_db.name, cpf=user_on_db.cpf),
    )

    assert isinstance(login_output.message, str)
    assert isinstance(login_output.user, UserOutput)

    assert login_output.user.id == user_on_db.id
    assert login_output.user.name == user_on_db.name


def test_user_login_output_schema_invalid(user_on_db):
    with pytest.raises(ValueError):
        UserLoginOutput(
            message=2,
            user=UserOutput(id=user_on_db.id, name=user_on_db.name, cpf=user_on_db.cpf),
        )

    with pytest.raises(ValueError):
        UserLoginOutput(
            message="String qualquer",
            user=UserOutput(id=2, name=user_on_db.name, cpf=user_on_db.cpf),
        )

    with pytest.raises(ValueError):
        UserLoginOutput(
            message="String qualquer",
            user=UserOutput(id=user_on_db.id, name="12Invalid", cpf=user_on_db.cpf),
        )

    with pytest.raises(ValueError):
        UserLoginOutput(
            message="String qualquer",
            user=UserOutput(id=user_on_db.id, name=user_on_db.name, cpf=333),
        )

def test_user_schema_password_invalid():
    with pytest.raises(ValueError):
        UserCreate(
            name="Spiggas",
            cpf="529.982.247-25",
            password="SPIGGAS7!"
        )
    
    with pytest.raises(ValueError):
        UserCreate(
            name="Spiggas",
            cpf="529.982.247-25",
            password="Spiggas!"
        )

    with pytest.raises(ValueError):
        UserCreate(
            name="Spiggas",
            cpf="529.982.247-25",
            password="Spiggas7"
        )

def test_user_schema_cpf_invalid():
    with pytest.raises(ValueError):
        UserCreate(
            name="Spiggas",
            cpf="111.111.111-11",
            password="Spiggas7!"
        )
    
    with pytest.raises(ValueError):
        UserCreate(
            name="Spiggas",
            cpf="529.982.247-35",
            password="Spiggas7!"
        )
