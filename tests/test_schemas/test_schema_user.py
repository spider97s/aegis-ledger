import pytest
from app.schemas.user import UserCreate 

def test_schema_user_create():
    user = UserCreate(
        name='Testing',
        cpf='529.982.247-25',
        password='Testing1!'
    )

    assert user.dict() == {
        'name': 'Testing',
        'cpf': '529.982.247-25',
        'password': user.password
    }

def test_schema_user_invalid():
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='529.982.247-25',
        password='Testing1!' 
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='Testing1!' 
        )
    
    with pytest.raises(ValueError):
        user = UserCreate(
        name='tt',
        cpf='00005',
        password='error!' 
        )