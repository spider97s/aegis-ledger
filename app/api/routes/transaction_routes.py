from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.auth.deps import get_current_user
from app.db.models import User
from app.repository.transaction import TransactionRepository
from app.schemas.transaction import TransactionInput, TransactionOutput
from app.use_cases.transaction import TransactionUseCase

router = APIRouter(prefix="/transaction", tags=["Transaction"])


def get_idempotency_key(
    key: UUID = Header(alias="Idempotency-Key"),
) -> UUID:
    return key


def _set_replayed_header(response: Response, uc: TransactionUseCase) -> None:
    if uc.replayed:
        response.headers["Idempotency-Replayed"] = "true"


@router.post(
    "/deposit/{source_account_id}",
    description="deposit",
    response_model=TransactionOutput,
    status_code=status.HTTP_200_OK,
)
def deposit(
    source_account_id: UUID,
    data: TransactionInput,
    response: Response,
    idempotency_key: UUID = Depends(get_idempotency_key),
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.deposit(
        source_account_id=source_account_id,
        amount=data.amount,
        user_id=current_user.id,
        idempotency_key=idempotency_key,
    )

    _set_replayed_header(response, uc)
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
    response: Response,
    idempotency_key: UUID = Depends(get_idempotency_key),
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    if data.destination_account_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Conta de destino obrigatória",
        )

    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.transfer(
        source_account_id=source_account_id,
        destination_account_id=data.destination_account_id,
        amount=data.amount,
        user_id=current_user.id,
        idempotency_key=idempotency_key,
    )

    _set_replayed_header(response, uc)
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
    response: Response,
    idempotency_key: UUID = Depends(get_idempotency_key),
    db_session: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.withdraw(
        source_account_id=source_account_id,
        amount=data.amount,
        user_id=current_user.id,
        idempotency_key=idempotency_key,
    )

    _set_replayed_header(response, uc)
    return transaction
