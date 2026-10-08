from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt import get_user_id_from_token
from app.api.routes.deps import get_db_session
from app.repository.user import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")

def get_current_user(
        token: str = Depends(oauth2_scheme),
        db_session : Session = Depends(get_db_session) 
):
    user_id = get_user_id_from_token(token)

    rep = UserRepository(db_session=db_session)

    user = rep.get_user_by_id(user_id=user_id)

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credencias inválidas")
    
    return user