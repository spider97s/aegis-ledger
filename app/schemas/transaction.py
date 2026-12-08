from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.types.transactionType import TransactionType


class Transaction(BaseModel):
    id: UUID
    type: TransactionType
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2, allow_inf_nan=False)
    source_account_id: UUID | None
    destination_account_id: UUID | None


class TransactionOutput(BaseModel):
    id: UUID
    type: TransactionType
    amount: Decimal
    source_account_id: UUID
    destination_account_id: UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionInput(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2, allow_inf_nan=False)
    source_account_id: UUID
    destination_account_id: UUID | None
