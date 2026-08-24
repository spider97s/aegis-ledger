import pytest
import uuid

from app.schemas.accounts import Account, AccountCreate, AccountOutput, AccountUpdate

def test_schema_account_create():
    account = AccountCreate(
        name='Conta Teste',
        balance=100.00,
        user_id=uuid.uuid4()
    )

    assert account.model_dump() == {
        'name': 'Conta Teste',
        'balance': 100.00,
        'user_id': account.user_id
    }

def test_schema_account_create_invalid():
    with pytest.raises(ValueError):
        account = AccountCreate(
            name='12',
            balance=100.00,
            user_id=uuid.uuid4()
        )
    
    with pytest.raises(ValueError):
        account = AccountCreate(
            name='Testing',
            balance=-1,
            user_id=uuid.uuid4()
        )
    
    with pytest.raises(ValueError):
        account = AccountCreate(
            name='Testing',
            balance=100.00,
            user_id=1
        )

def test_schema_account():
    account = Account(
        id = uuid.uuid4(),
        name='Testing',
        balance=100.0,
        user_id= uuid.uuid4()
    )

    assert account.model_dump() == {
        "id":account.id,
        "name":'Testing',
        "balance":100.0,
        "user_id": account.user_id
    }

def test_schema_account_invalid():
    with pytest.raises(ValueError):
        account = Account(
            id = 1,
            name='Testing',
            balance=100.0,
            user_id= uuid.uuid4()
        )

    with pytest.raises(ValueError):
        account = Account(
            id = uuid.uuid4(),
            name='T12',
            balance=100.0,
            user_id= uuid.uuid4()
        )
    with pytest.raises(ValueError):
        account = Account(
            id = uuid.uuid4(),
            name='Testing',
            balance='not',
            user_id= uuid.uuid4()
        )

    with pytest.raises(ValueError):
        account = Account(
            id = uuid.uuid4(),
            name='Testing',
            balance=100.0,
            user_id= 1
        )

def test_schema_account_output():
    account = AccountOutput(
        id=uuid.uuid4(),
        name='Testing',
        balance=100.00
    )

    assert account.model_dump() == {
        'id': account.id,
        'name': 'Testing',
        'balance': 100.00
    }

def test_schema_account_output_invalid():
    with pytest.raises(ValueError):
        account = AccountOutput(
            id=1,
            name='Testing',
            balance=100.00
        )

    with pytest.raises(ValueError):
        account = AccountOutput(
            id='102zp-110',
            name='Test10ing',
            balance=100.00
        )

    with pytest.raises(ValueError):
        account = AccountOutput(
            id='102zp-110',
            name='10test',
            balance='100.00'
        )

def test_account_schema_account_update():
    update = AccountUpdate(
        name="Testing"
    )

    assert update.model_dump() == {
        "name": "Testing"
    }

def test_account_schema_account_update_invalid():
    with pytest.raises(ValueError):
        update = AccountUpdate(
        name="Testin12g!4"
    )
