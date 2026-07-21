import pytest
import uuid
from app.schemas.user import UserCreate, User, UserOutput 
from datetime import datetime

def test_schema_user_create():
    user = UserCreate(
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!',
    )

    assert user.model_dump() == {
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'password': user.password,
    }

def test_schema_user_create_invalid():
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='529.982.247-25',
        password='Testing1!',
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='Testing1!',
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='error!',
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='529.982.247-25',
        password='Testing1!',
        )


def test_schema_user():
    user =  User(
        id=uuid.uuid4(),
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!',
        accounts=None,
    )

    assert user.model_dump() == {
        'id': user.id,
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'password': 'Testing1!',
        'accounts': None,
    }

def test_schema_user_invalid():
    with pytest.raises(ValueError):
        user =  User(
            id=1,
            name='Testing',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=None,
    )
    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='tt',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=None,
        )
    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='00',
            password='Testing1!',
            accounts=None,
        )

    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='529.982.247-25',
            password='tt',
            accounts=None,
        )

    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=10,
        )


def test_schema_user_output():
    user = UserOutput(
        id='10z1Axba',
        name='Testing',
        cpf='529.982.247-25',
        accounts=None,
    )

    assert user.model_dump() == {
        'id': '10z1Axba',
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'accounts': None,
    }

def test_schema_user_output_invalid():
    with pytest.raises(ValueError):
        user = UserOutput(
            id=1,
            name='Testing',
            cpf='529.982.247-25',
            accounts=None,
    )
    
    with pytest.raises(ValueError):
        user = UserOutput(
            id='testing',
            name='tt',
            cpf='529.982.247-25',
            accounts=None,
    )
    
    with pytest.raises(ValueError):
        user = UserOutput(
            id='testing',
            name='Testing',
            cpf='00',
            accounts=None,
        )

    with pytest.raises(ValueError):
        user = UserOutput(
            id='testing',
            name='Testing',
            cpf='529.982.247-25',
            accounts=1,
    )