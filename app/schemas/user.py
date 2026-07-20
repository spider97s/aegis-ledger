from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from app.types.name import Name
from app.types.cpf import CPF
from app.types.password import Password
from app.schemas.accounts import Accounts

class UserCreate(BaseModel):
    name : Name 
    cpf : CPF 
    password : Password
    created_at: datetime
    
class User(BaseModel):
    id : UUID
    name : Name 
    cpf : CPF
    password : Password
    accounts : list[Accounts] | None 
    created_at: datetime

class UserOutput(BaseModel):
    id: UUID 
    name: Name
    cpf: CPF
    accounts: list[Accounts] | None 
