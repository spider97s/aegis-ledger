from fastapi import status
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Transaction as TransactionModel


class StatementRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def get_account_transactions(
        self, account_id, type=None, start_date=None, end_date=None
    ):
        query = self.db_session.query(TransactionModel).filter(
            (TransactionModel.source_account_id == account_id)
            | (TransactionModel.destination_account_id == account_id)
        )

        if not query:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhuma transação encontrada",
            )

        if start_date:
            query = query.filter(TransactionModel.created_at >= start_date)

        if end_date:
            query = query.filter(TransactionModel.created_at <= end_date)

        if type:
            query = query.filter(TransactionModel.type == type)

        return query.order_by(TransactionModel.created_at.desc()).all()
