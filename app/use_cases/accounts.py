import uuid
from decouple import config 

from passlib.context import CryptContext

from app.schemas.accounts import AccountCreate, Account, AccountOutput
from app.repository.accounts import AccountRepository


crypt_context = CryptContext(schemes=['sha256_crypt'])

class AccountUseCases:
    def __init__(self, repository: AccountRepository):
        self.repository = repository

    def create(self, account_base: AccountCreate):
        account = Account(
            id=str(uuid.uuid4()),
            name=account_base.name,
            balance=account_base.balance,
            user_id=str(account_base.user_id)
        )

        return self.repository.create(account=account, user_id=account_base.user_id)
    
    def deposit(self, account: Account, ammount):

        return self.repository.deposit(account=account, ammount=ammount)
    
    def withdrawal(self, account : Account, ammount):

        return self.repository.withdrawal(account=account, ammount=ammount)

    def check_balance(self, account : Account):

        return self.repository.check_balance(account=account)