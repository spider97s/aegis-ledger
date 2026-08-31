import pytest

import uuid 
from app.schemas.statement import StatementOutput, StatementInput

def test_account_statmet_output():
    statement = StatementOutput(
        account_id=uuid.uuid4(),
        current_balance= 300.0,
        transactions=None 
    )

    assert statement.model_dump() == {
        "account_id": statement.account_id,
        "current_balance": 300,
        "transactions": None
    }

def test_account_statmet_output_invalid():
    with pytest.raises(ValueError):
        statement = StatementOutput(
            account_id=1,
            current_balance= 300.0,
            transactions=None 
        )
    
    with pytest.raises(ValueError):
        statement = StatementOutput(
            account_id=uuid.uuid4(),
            current_balance= "error perror",
            transactions=None 
        )
    
    with pytest.raises(ValueError):
        statement = StatementOutput(
            account_id=uuid.uuid4(),
            current_balance= 300.0,
            transactions=1 
        )

def test_statement_input():
    statement = StatementInput(
        account_id=uuid.uuid4(),
        type=None,
        start_date=None,
        end_date=None
    )

    assert statement.model_dump() == {
        "account_id": statement.account_id,
        "type": None,
        "start_date": None,
        "end_date": None
    }

def test_statement_input_invalid():
    with pytest.raises(ValueError):
        statement = StatementInput(
            account_id=1,
            type=None,
            start_date=None,
            end_date=None
    )
    
    with pytest.raises(ValueError):
        statement = StatementInput(
            account_id=1,
            type="Error",
            start_date=None,
            end_date=None
    )
        
    with pytest.raises(ValueError):
        statement = StatementInput(
            account_id=uuid.uuid4(),
            type=None,
            start_date="Error Perror",
            end_date=None
    )
        
    with pytest.raises(ValueError):
        statement = StatementInput(
            account_id=uuid.uuid4(),
            type=None,
            start_date=None,
            end_date="Error Perror"
    )