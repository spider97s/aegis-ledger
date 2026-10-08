import uuid 
from uuid import UUID

from app.schemas.transaction import Transaction
from decimal import Decimal

from app.repository.transaction import TransactionRepository
from app.types.transactionType import TransactionType

class TransactionUseCase:
    def __init__(self, repository : TransactionRepository):
        self.repository = repository
    
    def transfer(self, source_account_id : UUID, destination_account_id : UUID, amount : Decimal, user_id : UUID):

        self._validate_account_owner(
            account_id=source_account_id,
            user_id=user_id
        )

        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.TRANSFER,
            amount=amount,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id
        )

        return self.repository.transfer(transaction=transaction)
    
    def deposit(self, source_account_id : UUID, amount : Decimal, user_id : UUID):
        
        self._validate_account_owner(
            account_id=source_account_id,
            user_id=user_id
        )

        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.DEPOSIT,
            amount=amount,
            source_account_id=source_account_id, # mudar isso depois
            destination_account_id=None
        )

        return self.repository.deposit(transaction=transaction)
    
    def withdraw(self, source_account_id : UUID, amount : Decimal, user_id : UUID):
        
        self._validate_account_owner(
            account_id=source_account_id,
            user_id=user_id
        )

        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=amount,
            source_account_id=source_account_id,
            destination_account_id=None
        )

        return self.repository.withdraw(transaction=transaction)
    
    def _validate_account_owner(self, account_id : UUID, user_id : UUID):
        account = self.repository._get_acc_by_id(id=account_id)

        if not account:
            raise ValueError("Account not found")
        
        if account.user_id != user_id:
            raise PermissionError("You don't have permission")
        
        return account