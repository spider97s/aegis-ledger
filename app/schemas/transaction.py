from pydantic import BaseModel, field_validator
from uuid import UUID
from typing import Literal
from decimal import Decimal

class Transaction(BaseModel):
    id : UUID
    type : Literal['Saque','Deposito'] 
    amount : Decimal
    user_id : UUID 

    @field_validator('amount')
    def validate_amount(cls, value):
        if value <= 0:
            raise ValueError('Valor inválido')
        
        return value 

class TransactionOutput(BaseModel):
    id : UUID
    type : Literal['Saque', 'Deposito'] 
    amount : Decimal

    # melhorar esse output
    @field_validator('amount')
    def validate_amount(cls, value):
        if value <= 0:
            raise ValueError('Valor inválido')
        
        return value 