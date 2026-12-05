from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models import User as UserModel
from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel


class AdminRepository:

    def __init__(self, db_session: Session):
        self.db_session = db_session

    def get_users(self, offset: int = 0, limit: int = 20):
        return (
            self.db_session.query(UserModel)
            .order_by(UserModel.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_user_by_id(self, user_id: UUID):
        return (
            self.db_session.query(UserModel)
            .filter_by(id=user_id)
            .first()
        )

    def get_accounts(self, offset: int = 0, limit: int = 20):
        return (
            self.db_session.query(AccountModel)
            .order_by(AccountModel.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_account_by_id(self, account_id: UUID):
        return (
            self.db_session.query(AccountModel)
            .filter_by(id=account_id)
            .first()
        )

    def get_transactions(self, offset: int = 0, limit: int = 20):
        return (
            self.db_session.query(TransactionModel)
            .order_by(
                TransactionModel.created_at.desc(),
                TransactionModel.id,
            )
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_transaction_by_id(self, transaction_id: UUID):
        return (
            self.db_session.query(TransactionModel)
            .filter_by(id=transaction_id)
            .first()
        )