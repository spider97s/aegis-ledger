from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.auth.deps import get_current_user
from app.db.models import User
from app.repository.accounts import AccountRepository
from app.schemas.accounts import AccountCreate, AccountOutput, AccountUpdate
from app.use_cases.accounts import AccountUseCases

router = APIRouter(prefix="/account", tags=["Account"])


@router.post(
    "/create", response_model=AccountOutput, status_code=status.HTTP_201_CREATED
)
def create_acount(
    account: AccountCreate,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_created = uc.create(account_base=account, user_id=current_user.id)

    return account_created


@router.put(
    "/update-name/{id}",
    description="update account name",
    response_model=AccountOutput,
    status_code=status.HTTP_200_OK,
)
def update_name(
    id: UUID,
    data: AccountUpdate,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_updated = uc.update_name(
        account_id=id, name=data.name, user_id=current_user.id
    )

    return account_updated


@router.get(
    "/balance/{id}", description="account balance", status_code=status.HTTP_200_OK
)
def get_balance(
    id: UUID,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_balance = uc.check_balance(account_id=id, user_id=current_user.id)

    return account_balance


@router.get(
    "/{id}",
    response_model=AccountOutput,
    description="get account",
    status_code=status.HTTP_200_OK,
)
def get_account(
    id: UUID,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = uc.get_account(account_id=id, user_id=current_user.id)

    return account


@router.delete(
    "/delete/{id}", description="delete account", status_code=status.HTTP_200_OK
)
def delete_account(
    id: UUID,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    uc.delete_account(account_id=id, user_id=current_user.id)
