from uuid import UUID

from fastapi import status, Depends, APIRouter

from sqlalchemy.orm import Session 

from app.api.routes.deps import get_db_session
from app.schemas.accounts import AccountCreate, AccountOutput, AccountUpdate
from app.repository.accounts import AccountRepository
from app.use_cases.accounts import AccountUseCases

router = APIRouter(prefix='/account')

@router.post('/create', response_model=AccountOutput, status_code=status.HTTP_201_CREATED)
def create_acount(
    account : AccountCreate, 
    db_session : Session = Depends(get_db_session)
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_created = uc.create(account_base=account)

    return account_created

@router.put('/update-name/{id}', description='update account name', response_model=AccountOutput, status_code=status.HTTP_200_OK)
def update_name(
    id : UUID,
    data: AccountUpdate,
    db_session : Session = Depends(get_db_session)
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_updated = uc.update_name(account_id=id, name=data.name)

    return account_updated

@router.get('/balance/{id}',description='account balance' ,status_code=status.HTTP_200_OK)
def get_balance(
    id : UUID,
    db_session : Session = Depends(get_db_session)
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account_balance = uc.check_balance(account_id=id)

    return account_balance

@router.get('/{id}', response_model=AccountOutput, description='get account', status_code=status.HTTP_200_OK)
def get_account(
    id : UUID,
    db_session : Session = Depends(get_db_session)
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    account = uc.get_account(account_id=id)

    return account

@router.delete('/delete/{id}',description='delete account' ,status_code=status.HTTP_200_OK)
def get_balance(
    id : UUID,
    db_session : Session = Depends(get_db_session)
):
    rep = AccountRepository(db_session=db_session)
    uc = AccountUseCases(repository=rep)

    uc.delete_account(account_id=id)