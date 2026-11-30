from uuid import UUID

from pydantic import BaseModel

from app.schemas.accounts import Account, AccountOutput
from app.types.cpf import CPF
from app.types.name import Name
from app.types.password import Password, PasswordOnDb


class UserCreate(BaseModel):
    name: Name
    cpf: CPF
    password: Password


class User(BaseModel):
    id: UUID
    name: Name
    cpf: CPF
    password: PasswordOnDb
    accounts: list[Account] | None


class UserLogin(BaseModel):
    cpf: CPF
    password: Password


class UserLoginOutput(BaseModel):
    message: str
    user: UserOutput | UserOutputDetail


class UserOutput(BaseModel):
    id: UUID
    name: Name
    cpf: CPF


class UserOutputDetail(BaseModel):
    id: UUID
    name: Name
    cpf: CPF
    accounts: list[AccountOutput] | None

    model_config = {"from_attributes": True}
