import pytest
import uuid
from fastapi.exceptions import HTTPException

from app.schemas.statement import StatementOutput
from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel

from app.use_cases.statement import StatementRepository
from app.repository.accounts import AccountRepository
from app.repository.transaction import TransactionRepository

from app.use_cases.statement import StatementUseCase
from app.use_cases.transaction import TransactionUseCase

from app.schemas.transaction import TransactionInput

def test_get_statement(db_session, account_on_db, another_account_on_db):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)
    trans_rep = TransactionRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)
    uc_trans = TransactionUseCase(repository=trans_rep)

    transaction = TransactionInput(
        amount=300,
        source_account_id=account_on_db.id,
        destination_account_id=another_account_on_db.id
    )

    uc_trans.transfer(
        source_account_id=transaction.source_account_id,              
        destination_account_id=transaction.destination_account_id,
        amount=transaction.amount)
    
    
    statment = uc.get_statment(account_id=account_on_db.id)
    another_statment = uc.get_statment(account_id=another_account_on_db.id)

    db_session.refresh(account_on_db)
    db_session.refresh(another_account_on_db)
    
    assert statment is not None
    assert statment.account_id == account_on_db.id
    assert statment.current_balance == account_on_db.balance

    assert another_statment is not None
    assert another_statment.account_id == another_account_on_db.id
    assert another_statment.current_balance == another_account_on_db.balance

def test_get_statement_invalid_id(db_session):
    stat_rep = StatementRepository(db_session=db_session)
    acc_rep = AccountRepository(db_session=db_session)

    uc = StatementUseCase(account_repository=acc_rep, statment_repository=stat_rep)

    with pytest.raises(HTTPException):
        uc.get_statment(account_id=uuid.uuid4())