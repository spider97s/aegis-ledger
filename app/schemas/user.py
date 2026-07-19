from app.schemas.base import CustomBaseModel
from app.types.name import Name
from app.types.cpf import CPF
from app.types.password import Password

class UserCreate(CustomBaseModel):
    name : Name 
    cpf : CPF 
    password : Password
    