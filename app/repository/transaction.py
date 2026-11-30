from fastapi import status
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.schemas.transaction import Transaction, TransactionOutput


class TransactionRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def transfer(self, transaction: Transaction):

        acc_or_db = self._get_acc_by_id(id=transaction.source_account_id)
        if not acc_or_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta de origem não existe",
            )

        acc_des_db = self._get_acc_by_id(id=transaction.destination_account_id)
        if not acc_des_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta de destino não existe",
            )

        if acc_or_db.balance < transaction.amount:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Saldo indisponível na conta de origem",
            )

        acc_or_db.balance -= transaction.amount
        acc_des_db.balance += transaction.amount

        transaction_on_db = TransactionModel(**transaction.model_dump())
        self._save(transaction=transaction_on_db)

        self._save_accs(account=acc_or_db)
        self._save_accs(account=acc_des_db)

        return TransactionOutput(  # otimizar isso aqui depois
            id=transaction_on_db.id,
            type=transaction_on_db.type,
            amount=transaction_on_db.amount,
            source_account_id=transaction_on_db.source_account_id,
            destination_account_id=transaction_on_db.destination_account_id,
            created_at=transaction_on_db.created_at,
        )

    def deposit(self, transaction: Transaction):
        if transaction.amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Não é possível fazer depósitos com valores menores ou iguais a 0",
            )

        account_on_db = (
            self.db_session.query(AccountModel)
            .filter_by(id=transaction.source_account_id)
            .first()
        )

        if not account_on_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Conta não encontrada"
            )

        account_on_db.balance += transaction.amount
        transaction_on_db = TransactionModel(**transaction.model_dump())

        self._save(transaction=transaction_on_db)
        self._save_accs(account=account_on_db)

        return TransactionOutput(  # otimizar isso aqui depois
            id=transaction_on_db.id,
            type=transaction_on_db.type,
            amount=transaction_on_db.amount,
            source_account_id=transaction_on_db.source_account_id,
            destination_account_id=None,
            created_at=transaction_on_db.created_at,
        )

    def withdraw(self, transaction: Transaction):
        if transaction.amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Não é possível fazer saques com valores menores ou iguais a 0",
            )

        account_on_db = (
            self.db_session.query(AccountModel)
            .filter_by(id=transaction.source_account_id)
            .first()
        )

        if not account_on_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Conta não encontrada"
            )

        if account_on_db.balance < transaction.amount:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Saldo indisponível",
            )

        account_on_db.balance -= transaction.amount
        transaction_on_db = TransactionModel(**transaction.model_dump())

        self._save(transaction=transaction_on_db)
        self._save_accs(account=account_on_db)

        return TransactionOutput(  # otimizar isso aqui depois
            id=transaction_on_db.id,
            type=transaction_on_db.type,
            amount=transaction_on_db.amount,
            source_account_id=transaction.source_account_id,
            destination_account_id=None,
            created_at=transaction_on_db.created_at,
        )

    def _get_acc_by_id(self, id):

        return self.db_session.query(AccountModel).filter_by(id=id).first()

    def _save(self, transaction: Transaction):
        self.db_session.add(transaction)
        self.db_session.commit()
        self.db_session.refresh(transaction)

    # temporário
    def _save_accs(self, account: AccountModel):
        self.db_session.add(account)
        self.db_session.commit()
        self.db_session.refresh(account)
