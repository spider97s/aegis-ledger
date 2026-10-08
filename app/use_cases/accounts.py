import uuid
from uuid import UUID

from passlib.context import CryptContext

from app.schemas.accounts import AccountCreate, Account, AccountOutput
from app.repository.accounts import AccountRepository
from app.types.name import AccountName

from fastapi import status, HTTPException

crypt_context = CryptContext(schemes=['sha256_crypt'])

class AccountUseCases:
    def __init__(self, repository: AccountRepository):
        self.repository = repository

    def create(self, account_base: AccountCreate, user_id : UUID
):
        account = Account(
            id=str(uuid.uuid4()),
            name=account_base.name,
            balance=account_base.balance,
            user_id=str(account_base.user_id)
        )


        account_on_db = self.repository.create(account=account, user_id=user_id)
        return self._account_output(account=account_on_db)

    def update_name(self, account_id : UUID, name : AccountName, user_id : UUID):
        account = self.repository.get_by_id(account_id=account_id)

        if account.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        
        account = self.repository.update_name(account_id=account_id, name=name)

        return self._account_output(account=account)

    def check_balance(self, account_id : UUID, user_id : UUID):
        account = self.repository.get_by_id(account_id=account_id)

        if account.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

        return self.repository.check_balance(account_id=account_id)
    
    def get_account(self, account_id : UUID, user_id : UUID):
        account = self.repository.get_by_id(account_id=account_id)

        if account.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        
        account = self.repository.get_by_id(account_id=account_id)

        return self._account_output(account=account)
    
    def delete_account(self, account_id : UUID, user_id : UUID):
        account = self.repository.get_by_id(account_id=account_id)

        if account.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        
        return self.repository.delete_account(account_id=account_id)
    
    def _account_output(self, account : Account):
        return AccountOutput(
            id=account.id,
            name=account.name,
            balance=account.balance
        )