import uuid
from decouple import config 

from passlib.context import CryptContext

from app.schemas.user import UserCreate, User, UserOutput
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

        return self.repository.create(user=user)

    def login(self, cpf : CPF, password: Password):
        
        return self.repository.login(cpf=cpf, password=password)