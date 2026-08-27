import pytest
import uuid 

from app.schemas.transaction import Transaction, TransactionOutput, TransactionInput
from app.types.transactionType import TransactionType
from datetime import datetime

today = datetime.now()

def test_schema_transaction():
    transcation = Transaction(
        id = uuid.uuid4(),
        type=TransactionType.WITHDRAW,
        amount=197.00,
        source_account_id=uuid.uuid4(),
        destination_account_id=uuid.uuid4()
    ) 

    assert transcation.model_dump() == {
        'id' : transcation.id,
        'type': 'withdraw',
        'amount': 197.00,
        'source_account_id': transcation.source_account_id,
        'destination_account_id': transcation.destination_account_id
    }

def test_schema_transaction_invalid():
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = 1,
            type=TransactionType.WITHDRAW,
            amount=197.00,
            source_account_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type='Outro',
            amount=197.00,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=-100,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4()
        ) 
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=197.00,
            source_account_id=1,
            destination_account_id=uuid.uuid4()
        ) 
    
    with pytest.raises(ValueError):
        transcation = Transaction(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=197.00,
            source_account_id=uuid.uuid4(),
            destination_account_id=1
        ) 

def test_schema_transcation_output():
    transcation = TransactionOutput(
        id = uuid.uuid4(),
        type=TransactionType.WITHDRAW,
        amount=197.00,
        source_account_id= uuid.uuid4(),
        destination_account_id=None,
        created_at=today
    ) 

    assert transcation.model_dump() == {
        'id' : transcation.id,
        'type': 'withdraw',
        'amount': 197.00,
        'source_account_id': transcation.source_account_id,
        'destination_account_id': None,
        'created_at': today
    }

def test_schema_transaction_output_invalid():
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = 1,
            type=TransactionType.WITHDRAW,
            amount=197.00,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4(),
            date=datetime.now()
        ) 
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type="Sheesh",
            amount=197.00,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4(),
            date=datetime.now()
        ) 
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=-100,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4(),
            date=datetime.now()
            ) 
    
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=100,
            source_account_id=1,
            destination_account_id=uuid.uuid4(),
            date=datetime.now()
            ) 
        
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=100,
            source_account_id=uuid.uuid4(),
            destination_account_id=1,
            date=datetime.now()
            ) 
    
    with pytest.raises(ValueError):
        transcation = TransactionOutput(
            id = uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=100,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4(),
            date=2
            ) 
        
def test_schema_transaction_input():
    transaction_inp = TransactionInput(
        amount=300.0,
        source_account_id=uuid.uuid4(),
        destination_account_id=uuid.uuid4()
    )

    assert transaction_inp.model_dump() == {
        "amount": 300.0,
        "source_account_id": transaction_inp.source_account_id,
        "destination_account_id": transaction_inp.destination_account_id
    }

def test_schema_transaction_input_invalid():
    with pytest.raises(ValueError):
        transaction_inp = TransactionInput(
            amount=0,
            source_account_id=uuid.uuid4(),
            destination_account_id=uuid.uuid4()
    )

    with pytest.raises(ValueError):
        transaction_inp = TransactionInput(
            amount=0,
            source_account_id=None,
            destination_account_id=uuid.uuid4()
    )
    
    with pytest.raises(ValueError):
        transaction_inp = TransactionInput(
            amount=0,
            source_account_id=uuid.uuid4(),
            destination_account_id=1
    )