from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext
from app.schemas.user import User 
from app.db.models import User as UserModel
from fastapi import status
from fastapi.exceptions import HTTPException

crypt_context = CryptContext(schemes=['sha256_crypt'])

class UserRepository:
    def __init__(self, db_session : Session):
        self.db_session = db_session

    def create(self, user: User):
        user_on_db = UserModel(
            id=str(user.id),
            name=user.name,
            cpf=user.cpf,
            password=user.password,
            accounts=user.accounts
        )

        self.db_session.add(user_on_db)
        
        # tratar erro caso usuário ja exista
        try:
            self.db_session.commit()
            self.db_session.refresh(user_on_db)
            
            return user_on_db
        
        except IntegrityError:
            self.db_session.rollback()

            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Usuário já existe')

    def login(self,cpf, password): # futuramente add token de acesso
        user_on_db = self._get_user(cpf=cpf)

        if not user_on_db:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nenhum usuário cadastrado com esse CPF")
        
        if not crypt_context.verify(password, user_on_db.password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Senha inválida")
        
        return user_on_db
    
    def get_user_by_id(self, user_id):
        user_on_db = self.db_session.query(UserModel).filter_by(id=user_id).first()

        if not user_on_db:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Nenhum usuário com esse id')

        return user_on_db
    
    def _get_user(self, cpf):
        user_on_db = self.db_session.query(UserModel).filter_by(cpf=cpf).first()
        return user_on_db 