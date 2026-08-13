from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext
from app.schemas.accounts import Account 
from app.db.models import Account as AccountModel
from app.db.models import User as UserModel
from fastapi import status
from fastapi.exceptions import HTTPException

crypt_context = CryptContext(schemes=['sha256_crypt'])

class AccountRepository:
    def __init__(self, db_session : Session):
        self.db_session = db_session
    
    def create(self, account : Account, user_id : str):

        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhum usuário encontrado com esse id")

        account_on_db = AccountModel(**account.model_dump())

        self.db_session.add(account_on_db)
        
        try:
            self.db_session.commit()
            self.db_session.refresh(account_on_db)
            
            return account_on_db
        
        except IntegrityError:
            self.db_session.rollback()

            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Usuário já existe')
        
    
    def deposit(self, account : Account, ammount):

        if ammount <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valor inválido, não é possivel fazer depósitos com valores menores ou igual a 0")
        
        account_on_db = self.db_session.query(AccountModel).filter_by(id=account.id).first()

        if not account_on_db:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhuma conta encontrada com esse id")

        account_on_db.balance += ammount
        self.db_session.add(account_on_db)
        self.db_session.commit()

    def withdrawal(self, account: Account, ammount):

        if ammount <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valor inválido, não é possivel fazer saques com valores menores ou igual a 0")

        account_on_db = self.db_session.query(AccountModel).filter_by(id=account.id).first()

        if not account_on_db:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhuma conta encontrada com esse id")

        if ammount > account_on_db.balance:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Saldo indisponível")
        
        account_on_db.balance -= ammount
        self.db_session.add(account_on_db)
        self.db_session.commit()

    def check_balance(self, account : Account):

        account_on_db = self.db_session.query(AccountModel).filter_by(id=account.id).first()

        if not account_on_db:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhuma conta encontrada com esse id")
        
        balance = account_on_db.balance

        return balance