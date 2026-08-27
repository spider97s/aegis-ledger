import pytest
import uuid
from fastapi.exceptions import HTTPException

from app.use_cases.statement import StatementRepository
from app.repository.accounts import AccountRepository

from app.use_cases.statement import StatementUseCase

def test_get_statement(db_session, account_on_db):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)
    
    statement = uc.get_statment(account_id=account_on_db.id)

    assert statement is not None 
    assert statement.account_id == account_on_db.id
    assert statement.current_balance == account_on_db.balance


def test_get_statement_invalid_id(db_session):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)

    with pytest.raises(HTTPException):
        uc.get_statment(account_id=uuid.uuid4())