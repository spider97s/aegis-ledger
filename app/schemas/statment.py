from pydantic import BaseModel, field_validator

from uuid import UUID
from decimal import Decimal
from app.schemas.transaction import TransactionOutput

class StatmentOutput(BaseModel):
    account_id : UUID
    current_balance : Decimal 
    transactions : list[TransactionOutput] | None

    @field_validator('current_balance')
    def validate_balance(cls, num):
        if num <= 0:
            raise(ValueError)
        
        return num