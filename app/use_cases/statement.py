from datetime import datetime
from uuid import UUID

from fastapi import status
from fastapi.exceptions import HTTPException

from app.repository.accounts import AccountRepository
from app.repository.statement import StatementRepository
from app.schemas.statement import StatementOutput
from app.schemas.transaction import TransactionOutput
from app.types.transactionType import TransactionType


class StatementUseCase:
    def __init__(
        self,
        account_repository: AccountRepository,
        statment_repository: StatementRepository,
    ):
        self.account_repository = account_repository
        self.statment_repository = statment_repository

    def get_statment(
        self,
        account_id: UUID,
        type: TransactionType | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ):
        account = self.account_repository.get_by_id(account_id)

        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum usuário encontrado com esse id",
            )

        transactions = self.statment_repository.get_account_transactions(
            account_id, type, start_date, end_date
        )

        return StatementOutput(
            account_id=account.id,
            current_balance=account.balance,
            transactions=[TransactionOutput.model_validate(t) for t in transactions],
        )
