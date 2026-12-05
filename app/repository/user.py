from fastapi import status
from fastapi.exceptions import HTTPException
from passlib.context import CryptContext
from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.schemas.user import User
from app.types.user_role import UserRole

crypt_context = CryptContext(schemes=["sha256_crypt"])


class UserRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def create(self, user: User):
        user_on_db = UserModel(
            id=str(user.id),
            name=user.name,
            cpf=user.cpf,
            password=user.password,
            accounts=user.accounts,
            role=UserRole.USER,
        )

        self.db_session.add(user_on_db)

        # tratar erro caso usuário ja exista
        try:
            self.db_session.commit()
            self.db_session.refresh(user_on_db)

            return user_on_db

        except IntegrityError:
            self.db_session.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Usuário já existe"
            )

    def login(self, cpf, password):  # futuramente add token de acesso
        user_on_db = self._get_user(cpf=cpf)

        if not user_on_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum usuário cadastrado com esse CPF",
            )

        if not crypt_context.verify(password, user_on_db.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Senha inválida"
            )

        return user_on_db

    def delete(self, id):
        user_on_db = self.get_user_by_id(user_id=id)

        account_exists = self.db_session.scalar(
            select(exists().where(AccountModel.user_id == id))
        )

        if account_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Não é possivel deleter um usuário que contem contas ativas",
            )

        self.db_session.delete(user_on_db)
        self.db_session.commit()

    def get_user_by_id(self, user_id):
        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nenhum usuário com esse id",
            )

        return user_on_db

    def _get_user(self, cpf):
        user_on_db = self.db_session.query(UserModel).filter_by(cpf=cpf).first()
        return user_on_db
