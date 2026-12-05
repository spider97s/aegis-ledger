from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jwt.exceptions import InvalidTokenError

from app.api.routes.deps import get_db_session
from app.auth.jwt import decode_access_token
from app.db.models import User as UserModel
from app.repository.user import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db_session: Session = Depends(get_db_session)
) -> UserModel:
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Validação e decodificação do token
    try:
        payload = decode_access_token(token)

        subject = payload.get("sub")

        if not isinstance(subject, str) or not subject:
            raise credentials_exception

        user_id = UUID(subject)

    except (InvalidTokenError, ValueError) as exc:
        raise credentials_exception from exc

    # Consulta do usuário autenticado
    rep = UserRepository(db_session=db_session)

    try:
        user = rep.get_user_by_id(user_id=user_id)

    except HTTPException as exc:
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            raise credentials_exception from exc

        raise

    return user
