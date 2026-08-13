from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from app.types.name import Name
from app.types.cpf import CPF
from app.types.password import Password, PasswordOnDb
from app.schemas.accounts import Account

class UserCreate(BaseModel):
    name : Name 
    cpf : CPF 
    password : Password
    
class User(BaseModel):
    id : UUID
    name : Name 
    cpf : CPF
    password : PasswordOnDb
    accounts : list[Account] | None 

class UserOutput(BaseModel):
    id: str 
    name: Name
    cpf: CPF
     
class UserOutputDetail(BaseModel):
    id : UUID
    name : Name 
    cpf : CPF
    password : PasswordOnDb
    accounts : list[Account] | None 
    
    model_config = {
        "from_attributes": True
    }