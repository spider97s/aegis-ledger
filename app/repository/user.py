from passlib.context import CryptContext
from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database_errors import get_constraint_name, translate_database_error
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from app.exceptions.auth import InvalidCredentialsError
from app.exceptions.user import (
    CPFAlreadyRegisteredError,
    UserAlreadyExistsError,
    UserHasActiveAccountsError,
    UserNotFoundError,
)
from app.schemas.user import User
from app.types.user_role import UserRole

crypt_context = CryptContext(schemes=["sha256_crypt"])


class UserRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def create(self, user: User):
        # A consulta antecipa o erro comum; a UNIQUE do banco continua sendo
        # a garantia de unicidade para requisições concorrentes.
        if self._get_user(cpf=user.cpf) is not None:
            raise CPFAlreadyRegisteredError()

        user_on_db = UserModel(
            id=str(user.id),
            name=user.name,
            cpf=user.cpf,
            password=user.password,
            accounts=user.accounts,
            role=UserRole.USER,
        )

        try:
            self.db_session.add(user_on_db)
            self.db_session.commit()
        except IntegrityError as exc:
            self.db_session.rollback()
            constraint = get_constraint_name(exc, sqlstate="23505")
            if constraint in {"users_cpf_key", "uq_users_cpf"}:
                raise CPFAlreadyRegisteredError() from exc
            if constraint in {"users_pkey", "users_id_key", "uq_users_id"}:
                raise UserAlreadyExistsError() from exc
            raise translate_database_error(exc) from exc
        except SQLAlchemyError as exc:
            self.db_session.rollback()
            raise translate_database_error(exc) from exc

        self.db_session.refresh(user_on_db)
        return user_on_db

    def login(self, cpf, password):
        user_on_db = self._get_user(cpf=cpf)

        # As duas falhas de login têm o mesmo status, código e mensagem.
        if not user_on_db:
            crypt_context.dummy_verify()
            raise InvalidCredentialsError()

        if not crypt_context.verify(password, user_on_db.password):
            raise InvalidCredentialsError()

        return user_on_db

    def delete(self, id):
        user_on_db = self.get_user_by_id(user_id=id)

        account_exists = self.db_session.scalar(
            select(exists().where(AccountModel.user_id == id))
        )

        if account_exists:
            raise UserHasActiveAccountsError()

        try:
            self.db_session.delete(user_on_db)
            self.db_session.commit()
        except SQLAlchemyError as exc:
            self.db_session.rollback()
            # A restrição FK também protege contra inserções concorrentes.
            if isinstance(exc, IntegrityError) and get_constraint_name(
                exc, sqlstate="23503"
            ) in {"accounts_user_id_fkey", "fk_accounts_user_id_users"}:
                raise UserHasActiveAccountsError() from exc
            raise translate_database_error(exc) from exc

    def get_user_by_id(self, user_id):
        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise UserNotFoundError("Nenhum usuário com esse id")

        return user_on_db

    def _get_user(self, cpf):
        return self.db_session.query(UserModel).filter_by(cpf=cpf).first()
