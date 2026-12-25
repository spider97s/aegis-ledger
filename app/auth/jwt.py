from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from app.config.settings import settings
from app.exceptions.auth import ExpiredTokenError, InvalidAccessTokenError

SECRET_KEY = settings.SECRET_KEY.get_secret_value()
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE = settings.ACCESS_TOKEN_EXPIRE


def create_access_token(user_id: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE)

    payload = {
        "sub": str(user_id),
        "exp": exp,
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    return token


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )


def get_user_id_from_token(token: str) -> str:
    try:
        payload = decode_access_token(token)

    except ExpiredSignatureError as exc:
        raise ExpiredTokenError() from exc

    except InvalidTokenError as exc:
        raise InvalidAccessTokenError() from exc

    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id:
        raise InvalidAccessTokenError()

    return user_id
