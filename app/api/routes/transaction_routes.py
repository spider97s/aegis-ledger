from uuid import UUID

from fastapi import status, Response, Depends, APIRouter

from sqlalchemy.orm import Session 
from decimal import Decimal

from app.api.routes.deps import get_db_session
from app.schemas.transaction import Transaction, TransactionOutput, TransactionInput
from app.repository.transaction import TransactionRepository
from app.use_cases.transaction import TransactionUseCase
from app.types.transactionType import TransactionType

router = APIRouter(prefix='/transaction')

@router.post('/deposit/{id}', description='deposit', response_model=TransactionOutput, status_code=status.HTTP_200_OK)
def deposit(
    id : UUID,
    data : TransactionInput, 
    db_session : Session = Depends(get_db_session)
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.deposit(
        source_account_id=id, 
        amount=data.amount
    )

    return transaction


@router.post('/transfer', description='transfer', response_model=TransactionOutput, status_code=status.HTTP_200_OK)
def transfer(
    data : TransactionInput,
    db_session : Session = Depends(get_db_session)
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.transfer(
        source_account_id=data.source_account_id,
        destination_account_id=data.destination_account_id,
        amount=data.amount
    )

    return transaction 

@router.post('/withdraw', description='withdraw', response_model=TransactionOutput, status_code=status.HTTP_200_OK)
def transfer(
    data : TransactionInput,
    db_session : Session = Depends(get_db_session)
):
    rep = TransactionRepository(db_session=db_session)
    uc = TransactionUseCase(repository=rep)

    transaction = uc.withdraw(
        source_account_id=data.source_account_id, 
        amount=data.amount
    )

    return transaction 