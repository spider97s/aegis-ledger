from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt import decode_access_token
from app.api.routes.deps import get_db_session
from app.repository.user import UserRepository

from app.db.models import User as UserModel
from app.api.routes.deps import get_db_session
from app.repository.user import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")

def get_current_user(token: str = Depends(oauth2_scheme), db_session: Session = Depends(get_db_session)) -> UserModel:

    try:
        payload = decode_access_token(token)

        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Token inválido")

        rep = UserRepository(db_session=db_session)

        user = rep.get_user_by_id(user_id)

        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="User not found")

        return user

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Token inválido")