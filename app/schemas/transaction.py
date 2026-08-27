from pydantic import BaseModel, field_validator
from uuid import UUID
from typing import Literal
from decimal import Decimal

from app.schemas.accounts import Account
from app.types.transactionType import TransactionType
from app.types.name import AccountName

from datetime import datetime

class Transaction(BaseModel):
    id : UUID
    type : TransactionType
    amount : Decimal
    source_account_id: UUID | None
    destination_account_id: UUID | None

    @field_validator('amount')
    def validate_amount(cls, value):
        if value <= 0:
            raise ValueError('Valor inválido')
        
        return value 

class TransactionOutput(BaseModel):
    id : UUID
    type : TransactionType
    amount : Decimal
    source_account_id: UUID
    destination_account_id: UUID | None 
    created_at : datetime

    model_config = {
        "from_attributes": True
    }

class TransactionInput(BaseModel):
    amount : Decimal
    source_account_id: UUID
    destination_account_id: UUID | None 

    @field_validator('amount')
    def validate_amount(cls, value):
        if value <= 0:
            raise ValueError('Valor inválido')
        
        return value 