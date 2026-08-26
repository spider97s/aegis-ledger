import pytest

import uuid 
from app.schemas.statment import StatmentOutput

def test_account_statmet_output():
    statment = StatmentOutput(
        account_id=uuid.uuid4(),
        current_balance= 300.0,
        transactions=None 
    )

    assert statment.model_dump() == {
        "account_id": statment.account_id,
        "current_balance": 300,
        "transactions": None
    }

def test_account_statmet_output_invalid():
    with pytest.raises(ValueError):
        statment = StatmentOutput(
            account_id=1,
            current_balance= 300.0,
            transactions=None 
        )
    
    with pytest.raises(ValueError):
        statment = StatmentOutput(
            account_id=uuid.uuid4(),
            current_balance= -100,
            transactions=None 
        )
    
    with pytest.raises(ValueError):
        statment = StatmentOutput(
            account_id=uuid.uuid4(),
            current_balance= 300.0,
            transactions=1 
        )