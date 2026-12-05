from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.auth.jwt import create_access_token
from app.auth.schemas import TokenResponse
from app.repository.user import UserRepository
from app.schemas.user import UserCreate, UserLogin, UserOutput
from app.use_cases.user import UserUseCases
from app.auth.deps import get_current_user
from app.db.models import User

router = APIRouter(prefix="/user")


@router.post(
    "/register", response_model=UserOutput, status_code=status.HTTP_201_CREATED
)
def user_register(user: UserCreate, db_session: Session = Depends(get_db_session)):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.create(user_base=user)

    return user


@router.post(
    "/login", response_model=TokenResponse, status_code=status.HTTP_200_OK
)  # add token
def user_login(data: UserLogin, db_session: Session = Depends(get_db_session)):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.login(cpf=data.cpf, password=data.password)

    token = create_access_token(user_id=user.id)

    return TokenResponse(access_token=token)


@router.get("/{user_id}", response_model=UserOutput, status_code=status.HTTP_200_OK)
def get_user(user_id: UUID, 
             db_session: Session = Depends(get_db_session),
             current_user : User = Depends(get_current_user),
             ):
    
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar este usuário.",
        )
    
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.get_user(user_id=user_id)

    return user


@router.delete(
    "/delete/{user_id}", description="delete user", status_code=status.HTTP_200_OK
)
def delete_user(user_id: UUID, db_session: Session = Depends(get_db_session),
                current_user: User = Depends(get_current_user)):
    
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para excluir este usuário.",
        )
    
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    uc.delete_user(user_id=user_id)

    return "usuário deletado com sucesso"  # melhorar resposta depois
