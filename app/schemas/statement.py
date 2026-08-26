from pydantic import BaseModel, field_validator

from uuid import UUID
from decimal import Decimal
from app.schemas.transaction import TransactionOutput

class StatementOutput(BaseModel):
    account_id : UUID
    current_balance : Decimal 
    transactions : list[TransactionOutput] | None
