from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.api.routes.error_responses import problem_responses
from app.auth.deps import get_current_user
from app.auth.jwt import create_access_token
from app.auth.schemas import TokenResponse
from app.db.models import User
from app.exceptions.user import UserOwnershipError
from app.repository.user import UserRepository
from app.schemas.user import UserCreate, UserLogin, UserOutput
from app.use_cases.user import UserUseCases

router = APIRouter(
    prefix="/user",
    tags=["User"],
    responses=problem_responses(422, 429, 500, 503),
)


@router.post(
    "/register",
    response_model=UserOutput,
    status_code=status.HTTP_201_CREATED,
    responses=problem_responses(409),
)
def user_register(user: UserCreate, db_session: Session = Depends(get_db_session)):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.create(user_base=user)

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    responses=problem_responses(401),
)  # add token
def user_login(data: UserLogin, db_session: Session = Depends(get_db_session)):
    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.login(cpf=data.cpf, password=data.password)

    token = create_access_token(user_id=user.id)

    return TokenResponse(access_token=token)


@router.get(
    "/{user_id}",
    response_model=UserOutput,
    status_code=status.HTTP_200_OK,
    responses=problem_responses(401, 403, 404),
)
def get_user(
    user_id: UUID,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):

    if current_user.id != user_id:
        raise UserOwnershipError()

    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    user = uc.get_user(user_id=user_id)

    return user


@router.delete(
    "/delete/{user_id}",
    description="delete user",
    status_code=status.HTTP_200_OK,
    responses=problem_responses(401, 403, 404, 409),
)
def delete_user(
    user_id: UUID,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):

    if current_user.id != user_id:
        raise UserOwnershipError("Você não tem permissão para excluir este usuário.")

    rep = UserRepository(db_session=db_session)
    uc = UserUseCases(repository=rep)

    uc.delete_user(user_id=user_id)

    return "usuário deletado com sucesso"  # melhorar resposta depois
