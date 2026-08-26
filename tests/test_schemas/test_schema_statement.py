import pytest

import uuid 
from app.schemas.statement import StatementOutput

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