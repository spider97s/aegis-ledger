import uuid
from decouple import config 

from app.schemas.transaction import Transaction

from app.repository.transaction import TransactionRepository
from app.types.transactionType import TransactionType

class TransactionUseCase:
    def __init__(self, repository : TransactionRepository):
        self.repository = repository
    
    def transfer(self, source_account_id, destination_account_id, amount):

        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.TRANSFER,
            amount=amount,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id
        )

        return self.repository.transfer(transaction=transaction)
    
    def deposit(self, source_account_id, amount):

        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.DEPOSIT,
            amount=amount,
            source_account_id=source_account_id,
            destination_account_id=None
        )

        return self.repository.deposit(transaction=transaction)
    
    def withdraw(self, source_account_id, amount):
        transaction = Transaction(
            id=uuid.uuid4(),
            type=TransactionType.WITHDRAW,
            amount=amount,
            source_account_id=source_account_id,
            destination_account_id=None
        )

        return self.repository.withdraw(transaction=transaction)