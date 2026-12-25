from uuid import UUID

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.auth.jwt import decode_access_token
from app.db.models import User as UserModel
from app.exceptions.auth import (
    AuthenticatedUserNotFoundError,
    ExpiredTokenError,
    InvalidAccessTokenError,
)
from app.exceptions.user import UserNotFoundError
from app.repository.user import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db_session: Session = Depends(get_db_session)
) -> UserModel:
    # Validação e decodificação do token.
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")

        if not isinstance(subject, str) or not subject:
            raise InvalidAccessTokenError()

        user_id = UUID(subject)
    except ExpiredSignatureError as exc:
        raise ExpiredTokenError() from exc
    except (InvalidTokenError, ValueError) as exc:
        raise InvalidAccessTokenError() from exc

    # Apenas usuário ausente vira erro de autenticação. Falhas técnicas
    # de banco continuam propagando para o tratamento global.
    rep = UserRepository(db_session=db_session)
    try:
        return rep.get_user_by_id(user_id=user_id)
    except UserNotFoundError as exc:
        raise AuthenticatedUserNotFoundError() from exc
