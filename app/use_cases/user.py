import uuid
from uuid import UUID
from decouple import config 

from passlib.context import CryptContext

from app.schemas.user import UserCreate, User, UserOutput, UserOutputDetail
from app.schemas.accounts import AccountOutput
from app.repository.user import UserRepository
from app.types.cpf import CPF
from app.types.password import Password

crypt_context = CryptContext(schemes=['sha256_crypt'])

class UserUseCases:
    def __init__(self, repository : UserRepository):
        self.repository = repository

    def create(self, user_base : UserCreate):
        user = User(
            id=str(uuid.uuid4()),
            name=user_base.name,
            cpf=user_base.cpf,
            password=crypt_context.hash(user_base.password),
            accounts=[]
        )

        user_on_db = self.repository.create(user=user)
        
        return UserOutput(
            id=user_on_db.id,
            name=user_on_db.name,
            cpf=user_on_db.cpf
        )

    def login(self, cpf : CPF, password: Password):
        user_on_db = self.repository.login(cpf=cpf, password=password)

        if user_on_db.accounts:
            
            return UserOutputDetail(
                id=user_on_db.id,
                name=user_on_db.name,
                cpf=user_on_db.cpf,
                accounts=[AccountOutput.model_validate(account)
                          for account in user_on_db.accounts]
            )
        
        return UserOutput(
            id=user_on_db.id,
            name=user_on_db.name,
            cpf=user_on_db.cpf
        )

    def get_user(self, user_id : UUID):
        user_on_db = self.repository.get_user_by_id(user_id=user_id)

        if user_on_db.accounts: # otimizar isso aqui
            
            return UserOutputDetail( 
                id=user_on_db.id,
                name=user_on_db.name,
                cpf=user_on_db.cpf,
                accounts=[AccountOutput.model_validate(account)
                          for account in user_on_db.accounts]
            )
        
        return UserOutput(
            id=user_on_db.id,
            name=user_on_db.name,
            cpf=user_on_db.cpf
        )
    
    def delete_user(self, user_id : UUID):
        return self.repository.delete(id=user_id)