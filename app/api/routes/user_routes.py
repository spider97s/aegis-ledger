from fastapi import status, Response, Depends, APIRouter

from sqlalchemy.orm import Session 

from app.api.routes.deps import get_db_session
from app.schemas.user import UserCreate, User, UserOutput, UserLogin, UserLoginOutput
from app.repository.user import UserRepository
from app.use_cases.user import UserUseCases


router = APIRouter(prefix='/user')

@router.post('/register', response_model=UserOutput, status_code=status.HTTP_201_CREATED) 
def user_register(
    user : UserCreate,
    db_session : Session = Depends(get_db_session)
):
   rep = UserRepository(db_session=db_session)
   uc = UserUseCases(repository=rep)

   user = uc.create(user_base=user)

   return user 

@router.post('/login', response_model=UserLoginOutput, status_code=status.HTTP_200_OK) # add token 
def user_login(
   data: UserLogin, 
   db_session : Session = Depends(get_db_session)
):
   rep = UserRepository(db_session=db_session)
   uc = UserUseCases(repository=rep)

   user = uc.login(
      cpf=data.cpf,
      password=data.password
   )

    # melhorar essa resposta
   return UserLoginOutput(
      message=f"Login realizada com sucesso, seja bem vindo {user.name}",
      user=user 
   )