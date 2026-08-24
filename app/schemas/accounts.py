from pydantic import BaseModel, field_validator

from uuid import UUID
from decimal import Decimal
from app.types.name import AccountName

class AccountCreate(BaseModel):
    name : AccountName
    balance : Decimal
    user_id : UUID

    @field_validator('balance')
    def validate_balance(cls, num):
        if num <= 0:
            raise(ValueError)
        
        return num

class Account(BaseModel):
    id : UUID
    name : AccountName
    balance: Decimal
    user_id : UUID

class AccountOutput(BaseModel):
    id : UUID
    name : AccountName
    balance : Decimal

    model_config = {
        "from_attributes": True
    }

class AccountUpdate(BaseModel):
    name : AccountName