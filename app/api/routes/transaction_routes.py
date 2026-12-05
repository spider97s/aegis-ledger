from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.auth.deps import get_current_user
from app.db.models import User
from app.repository.transaction import TransactionRepository
from app.schemas.transaction import TransactionInput, TransactionOutput
from app.use_cases.transaction import TransactionUseCase

router = APIRouter(prefix="/transaction", tags=["Transaction"])


@router.post(
    "/deposit/{source_account_id}",
    description="deposit",
    response_model=TransactionOutput,
    status_code=status.HTTP_200_OK,
)
def deposit(
    source_account_id: UUID,
    data: TransactionInput,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.deposit(
        source_account_id=source_account_id, amount=data.amount, user_id=current_user.id
    )

    return transaction


@router.post(
    "/transfer/{source_account_id}",
    description="transfer",
    response_model=TransactionOutput,
    status_code=status.HTTP_200_OK,
)
def transfer(
    source_account_id: UUID,
    data: TransactionInput,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.transfer(
        source_account_id=source_account_id,
        destination_account_id=data.destination_account_id,
        amount=data.amount,
        user_id=current_user.id,
    )

    return transaction


@router.post(
    "/withdraw/{source_account_id}",
    description="withdraw",
    response_model=TransactionOutput,
    status_code=status.HTTP_200_OK,
)
def withdraw(
    source_account_id: UUID,
    data: TransactionInput,
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.withdraw(
        source_account_id=source_account_id, amount=data.amount, user_id=current_user.id
    )

    return transaction
