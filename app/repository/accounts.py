from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database_errors import get_constraint_name, translate_database_error
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.exceptions.account import (
    AccountAlreadyExistsError,
    AccountHasBalanceError,
    AccountNotFoundError,
    AccountOwnershipError,
)
from app.exceptions.user import UserNotFoundError
from app.schemas.accounts import Account


class AccountRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def create(self, account: Account, user_id: str):
        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise UserNotFoundError("Nenhum usuário encontrado com esse id")

        if str(account.user_id) != str(user_id):
            raise AccountOwnershipError()

        account_on_db = AccountModel(**account.model_dump())

        account_exist = (
            self.db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
        )

        if account_exist:
            raise AccountAlreadyExistsError()

        try:
            self._save(account_on_db)
            self.db_session.commit()
        except IntegrityError as exc:
            self.db_session.rollback()
            constraint = get_constraint_name(exc, sqlstate="23505")
            if constraint in {"accounts_pkey", "accounts_id_key", "uq_accounts_id"}:
                raise AccountAlreadyExistsError() from exc
            raise translate_database_error(exc) from exc
        except SQLAlchemyError as exc:
            self.db_session.rollback()
            raise translate_database_error(exc) from exc

        self.db_session.refresh(account_on_db)
        return account_on_db

    def check_balance(self, account_id):
        account_on_db = self.get_by_id(account_id=account_id)

        if not account_on_db:
            raise AccountNotFoundError()

        return account_on_db.balance

    def update_name(self, account_id, name):
        account_on_db = self.get_by_id(account_id=account_id)

        if not account_on_db:
            raise AccountNotFoundError()

        try:
            account_on_db.name = name
            self._save(account=account_on_db)
            self.db_session.commit()
        except SQLAlchemyError as exc:
            self.db_session.rollback()
            raise translate_database_error(exc) from exc

        self.db_session.refresh(account_on_db)
        return account_on_db

    def get_by_id(self, account_id):
        account = self.db_session.query(AccountModel).filter_by(id=account_id).first()

        if not account:
            raise AccountNotFoundError()

        return account

    def delete_account(self, account_id):
        account = self.get_by_id(account_id=account_id)

        if account.balance != 0:
            raise AccountHasBalanceError()

        try:
            self.db_session.delete(account)
            self.db_session.commit()
        except SQLAlchemyError as exc:
            self.db_session.rollback()
            raise translate_database_error(exc) from exc

    def _save(self, account: AccountModel):
        self.db_session.add(account)
