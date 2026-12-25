from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.exceptions.account import AccountNotFoundError
from app.exceptions.transaction import (
    DestinationAccountNotFoundError,
    InsufficientBalanceError,
    SourceAccountNotFoundError,
)
from app.schemas.transaction import Transaction, TransactionOutput


class TransactionRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def lock_accounts(self, *ids: UUID | None) -> dict[UUID, AccountModel]:
        # Ordem estável: transferências A -> B e B -> A usam a mesma ordem.
        # populate_existing impede reutilizar saldo antigo do identity map.
        stmt = (
            select(AccountModel)
            .where(AccountModel.id.in_({id_ for id_ in ids if id_ is not None}))
            .order_by(AccountModel.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        accounts = self.db_session.execute(stmt).scalars().all()
        return {account.id: account for account in accounts}

    def transfer(
        self,
        transaction: Transaction,
        *,
        accounts: dict[UUID, AccountModel] | None = None,
    ) -> TransactionOutput:
        if accounts is None:
            accounts = self.lock_accounts(
                transaction.source_account_id, transaction.destination_account_id
            )
        acc_or_db = accounts.get(transaction.source_account_id)
        if not acc_or_db:
            raise SourceAccountNotFoundError()
        acc_des_db = accounts.get(transaction.destination_account_id)
        if not acc_des_db:
            raise DestinationAccountNotFoundError()
        if acc_or_db.balance < transaction.amount:
            raise InsufficientBalanceError("Saldo indisponível na conta de origem")

        acc_or_db.balance -= transaction.amount
        acc_des_db.balance += transaction.amount
        return self._save(TransactionModel(**transaction.model_dump()))

    def deposit(
        self,
        transaction: Transaction,
        *,
        accounts: dict[UUID, AccountModel] | None = None,
    ) -> TransactionOutput:
        if accounts is None:
            accounts = self.lock_accounts(transaction.source_account_id)
        account_on_db = accounts.get(transaction.source_account_id)
        if not account_on_db:
            raise AccountNotFoundError()
        account_on_db.balance += transaction.amount
        return self._save(TransactionModel(**transaction.model_dump()))

    def withdraw(
        self,
        transaction: Transaction,
        *,
        accounts: dict[UUID, AccountModel] | None = None,
    ) -> TransactionOutput:
        if accounts is None:
            accounts = self.lock_accounts(transaction.source_account_id)
        account_on_db = accounts.get(transaction.source_account_id)
        if not account_on_db:
            raise AccountNotFoundError()
        if account_on_db.balance < transaction.amount:
            raise InsufficientBalanceError()

        account_on_db.balance -= transaction.amount
        return self._save(TransactionModel(**transaction.model_dump()))

    def _get_acc_by_id(self, id: UUID):
        stmt = (
            select(AccountModel)
            .where(AccountModel.id == id)
            .execution_options(populate_existing=True)
        )
        return self.db_session.execute(stmt).scalar_one_or_none()

    def _save(self, transaction: TransactionModel) -> TransactionOutput:
        # As contas já pertencem à sessão. O flush grava saldo e transação
        # sem confirmar alterações; o Use Case é responsável pelo commit.
        self.db_session.add(transaction)
        self.db_session.flush()
        self.db_session.refresh(transaction)
        return TransactionOutput.model_validate(transaction)
