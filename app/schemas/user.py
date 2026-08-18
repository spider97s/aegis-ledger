from pydantic import BaseModel
from uuid import UUID
from app.types.name import Name
from app.types.cpf import CPF
from app.types.password import Password, PasswordOnDb
from app.schemas.accounts import AccountOutput, Account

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

class UserLogin(BaseModel):
    cpf : CPF
    password : Password

class UserLoginOutput(BaseModel):
    message : str 
    user : UserOutput | UserOutputDetail

class UserOutput(BaseModel):
    id: UUID  
    name: Name
    cpf: CPF
     
class UserOutputDetail(BaseModel):
    id : UUID
    name : Name 
    cpf : CPF
    accounts : list[AccountOutput] | None 
    
    model_config = {
        "from_attributes": True
    }