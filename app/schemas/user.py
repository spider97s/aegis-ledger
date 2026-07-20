from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from app.types.name import Name
from app.types.cpf import CPF
from app.types.password import Password
from app.schemas.accounts import Account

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
    accounts : list[Account] | None 
    created_at: datetime

class UserOutput(BaseModel):
    id: str 
    name: Name
    cpf: CPF
    accounts: list[str] | None 
