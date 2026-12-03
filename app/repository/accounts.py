from fastapi import status
from fastapi.exceptions import HTTPException
from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.schemas.accounts import Account

crypt_context = CryptContext(schemes=["sha256_crypt"])


class AccountRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def create(self, account: Account, user_id: str):

        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum usuário encontrado com esse id",
            )

        account_on_db = AccountModel(**account.model_dump())

        account_exist = (
            self.db_session.query(AccountModel).filter_by(id=account_on_db.id).first()
        )

        if account_exist:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Conta já existe"
            )

        self._save(account_on_db)

        try:
            self.db_session.commit()
            self.db_session.refresh(account_on_db)

            return account_on_db

        except IntegrityError:
            self.db_session.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Conta já existe"
            )

    def check_balance(self, account_id):

        account_on_db = self.get_by_id(account_id=account_id)

        if not account_on_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum conta encontrada com esse id",
            )

        return account_on_db.balance

    def update_name(self, account_id, name):

        account_on_db = self.get_by_id(account_id=account_id)

        if not account_on_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum conta encontrada com esse id",
            )

        account_on_db.name = name
        self._save(account=account_on_db)

        self.db_session.commit()
        self.db_session.refresh(account_on_db)

        return account_on_db

    def get_by_id(self, account_id):
        account = self.db_session.query(AccountModel).filter_by(id=account_id).first()

        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum conta encontrado com esse id",
            )

        return account

    def delete_account(self, account_id):
        account = self.get_by_id(account_id=account_id)

        if account.balance != 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Para exclusão de contas, o saldo deve estar zerados",
            )

        self.db_session.delete(account)
        self.db_session.commit()

    def _save(self, account: Account):
        self.db_session.add(account)
