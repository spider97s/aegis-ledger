from pydantic import BaseModel, field_validator

from uuid import UUID
from decimal import Decimal
from app.schemas.transaction import TransactionOutput
from datetime import datetime

class StatementOutput(BaseModel):
    account_id : UUID
    current_balance : Decimal 
    transactions : list[TransactionOutput] | None

class StatementInput(BaseModel):
    account_id : UUID
    start_date : datetime | None
    end_date : datetime | None