from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.transaction import TransactionOutput
from app.types.transactionType import TransactionType


class StatementOutput(BaseModel):
    account_id: UUID
    current_balance: Decimal
    transactions: list[TransactionOutput] | None


class StatementInput(BaseModel):
    account_id: UUID
    type: TransactionType | None
    start_date: datetime | None
    end_date: datetime | None
