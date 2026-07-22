import pytest
import uuid 
from app.schemas.transaction import Transaction, TransactionOutput

def test_schema_transaction():
    transcation = Transaction(
        id = uuid.uuid4(),
        type='Saque',
        amount=197.00,
        user_id=uuid.uuid4()
    ) 

    assert transcation.model_dump() == {
        'id' : transcation.id,
        'type': 'Saque',
        'amount': 197.00,
        'user_id': transcation.user_id
    }

def test_schema_transaction_invalid():
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = 1,
            type='Saque',
            amount=197.00,
            user_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type='Outro',
            amount=197.00,
            user_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type='Saque',
            amount=-100,
            user_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type='Saque',
            amount=197.00,
            user_id=1
        ) 

def test_schema_transcation_output():
    transcation = TransactionOutput(
        id = uuid.uuid4(),
        type='Saque',
        amount=197.00
    ) 

    assert transcation.model_dump() == {
        'id' : transcation.id,
        'type': 'Saque',
        'amount': 197.00,
    }

def test_schema_transaction_output_invalid():
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = 1,
            type='Saque',
            amount=197.00,
        ) 
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type='Outro',
            amount=197.00,
        ) 
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type='Saque',
            amount=-100,
            ) 