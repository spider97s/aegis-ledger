from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.api.routes.error_responses import problem_responses
from app.auth.permissions import require_role
from app.repository.admin import AdminRepository
from app.schemas.accounts import AccountOutput
from app.schemas.admin import AdminUserOutput
from app.schemas.transaction import TransactionOutput
from app.types.user_role import UserRole
from app.use_cases.admin import AdminUseCases

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
    responses=problem_responses(401, 403, 422, 429, 500, 503),
)


@router.get(
    "/users",
    response_model=list[AdminUserOutput],
    status_code=status.HTTP_200_OK,
)
def get_users(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_users(
        offset=offset,
        limit=limit,
    )


@router.get(
    "/users/{user_id}",
    responses=problem_responses(404),
    response_model=AdminUserOutput,
    status_code=status.HTTP_200_OK,
)
def get_user(
    user_id: UUID,
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_user(user_id=user_id)


@router.get(
    "/accounts",
    response_model=list[AccountOutput],
    status_code=status.HTTP_200_OK,
)
def get_accounts(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_accounts(
        offset=offset,
        limit=limit,
    )


@router.get(
    "/accounts/{account_id}",
    responses=problem_responses(404),
    response_model=AccountOutput,
    status_code=status.HTTP_200_OK,
)
def get_account(
    account_id: UUID,
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_account(account_id=account_id)


@router.get(
    "/transactions",
    response_model=list[TransactionOutput],
    status_code=status.HTTP_200_OK,
)
def get_transactions(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_transactions(
        offset=offset,
        limit=limit,
    )


@router.get(
    "/transactions/{transaction_id}",
    responses=problem_responses(404),
    response_model=TransactionOutput,
    status_code=status.HTTP_200_OK,
)
def get_transaction(
    transaction_id: UUID,
    db_session: Session = Depends(get_db_session),
):
    rep = AdminRepository(db_session=db_session)
    uc = AdminUseCases(repository=rep)

    return uc.get_transaction(
        transaction_id=transaction_id,
    )
