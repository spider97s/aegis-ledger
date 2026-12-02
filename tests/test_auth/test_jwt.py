import pytest
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTError

from app.auth.jwt import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    decode_access_token,
    get_user_id_from_token,
)


def test_create_access_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    assert token is not None
    assert isinstance(token, str)


def test_decode_access_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert isinstance(payload, dict)
    assert payload["sub"] == str(user_on_db.id)
    assert "exp" in payload


def test_get_user_id_from_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    user_id = get_user_id_from_token(token)

    assert user_id == str(user_on_db.id)


def test_jwt_payload_contains_valid_user_id(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert payload["sub"] == str(user_on_db.id)


def test_jwt_expiration_exists(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert "exp" in payload
    assert isinstance(payload["exp"], int)


def test_expired_token():
    payload = {
        "sub": "123",
        "exp": 0,
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with pytest.raises(ExpiredSignatureError):
        decode_access_token(token)


def test_invalid_token():
    token = "token.invalido.qualquer"

    with pytest.raises(JWTError):
        decode_access_token(token)


def test_tampered_token():
    token = create_access_token("test-user")

    header, payload, signature = token.split(".")

    tampered_signature = ("A" if signature[0] != "A" else "B") + signature[1:]

    tampered_token = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(JWTError):
        decode_access_token(tampered_token)


def test_token_without_sub():
    payload = {
        "exp": 9999999999,
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with pytest.raises(KeyError):
        get_user_id_from_token(token)
