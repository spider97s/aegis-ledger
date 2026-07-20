import pytest
import uuid
from app.schemas.user import UserCreate, User, UserOutput 
from datetime import datetime

def test_schema_user_create():
    user = UserCreate(
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!',
        created_at=datetime.now()
    )

    assert user.model_dump() == {
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'password': user.password,
        'created_at': user.created_at
    }

def test_schema_user_create_invalid():
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='529.982.247-25',
        password='Testing1!',
        created_at=datetime.now() 
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='Testing1!',
        created_at=datetime.now() 
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='error!',
        created_at=datetime.now() 
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='529.982.247-25',
        password='Testing1!',
        created_at=1
        )


def test_schema_user():
    user =  User(
        id=uuid.uuid4(),
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!',
        accounts=None,
        created_at=datetime.now()
    )

    assert user.model_dump() == {
        'id': user.id,
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'password': 'Testing1!',
        'accounts': None,
        'created_at': user.created_at
    }

def test_schema_user_invalid():
    with pytest.raises(ValueError):
        user =  User(
            id=1,
            name='Testing',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=None,
            created_at=datetime.now()
    )
    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='tt',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=None,
            created_at=datetime.now()
        )
    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='00',
            password='Testing1!',
            accounts=None,
            created_at=datetime.now()
        )

    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='529.982.247-25',
            password='tt',
            accounts=None,
            created_at=datetime.now()
        )

    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=10,
            created_at=datetime.now()
        )

    with pytest.raises(ValueError):
        user =  User(
            id=uuid.uuid4(),
            name='testing',
            cpf='529.982.247-25',
            password='Testing1!',
            accounts=None,
            created_at='10.20.12'
        )

def test_schema_user_output():
    user = UserOutput(
        id=uuid.uuid4(),
        name='Testing',
        cpf='529.982.247-25',
        accounts=None,
    )

    assert user.model_dump() == {
        'id': user.id,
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
            id=uuid.uuid4(),
            name='tt',
            cpf='529.982.247-25',
            accounts=None,
    )
    
    with pytest.raises(ValueError):
        user = UserOutput(
            id=uuid.uuid4(),
            name='Testing',
            cpf='00',
            accounts=None,
        )

    with pytest.raises(ValueError):
        user = UserOutput(
            id=uuid.uuid4(),
            name='Testing',
            cpf='529.982.247-25',
            accounts=1,
    )