from jose import jwt, JWTError, ExpiredSignatureError
from decouple import config
from datetime import datetime, timedelta, timezone

SECRET_KEY = config('SECRET_KEY')
ALGORITHM = config('ALGORITHM')
ACCESS_TOKEN_EXPIRE = config('ACCESS_TOKEN_EXPIRE', cast=int)

def create_access_token(user_id : str):
    exp = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE)

    payload = {
        "sub" : str(user_id),
        "exp" : exp
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token

def decode_access_token(token:str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )

def get_user_id_from_token(token:str) -> str:
    try:
        payload = decode_access_token(token)
        return payload["sub"]

    except ExpiredSignatureError:
        raise ValueError("Token expirado")

    except JWTError:
        raise ValueError("Token inválido")