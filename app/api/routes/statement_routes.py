from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.routes.deps import get_db_session
from app.repository.accounts import AccountRepository
from app.repository.statement import StatementRepository
from app.schemas.statement import StatementInput, StatementOutput
from app.use_cases.statement import StatementUseCase

router = APIRouter(prefix="/statement", tags=["Statement"])


# post pois envia 'dados complexos'
@router.post(
    "/{id}", response_model=StatementOutput, status_code=status.HTTP_200_OK
)  # mudar pra passar id no body
def get_statement(
    id: UUID, data: StatementInput, db_session: Session = Depends(get_db_session)
):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)

    statement = uc.get_statment(
        account_id=id,
        type=data.type,
        start_date=data.start_date,
        end_date=data.end_date,
    )

    return statement
