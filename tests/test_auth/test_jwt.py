import jwt
import pytest
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from datetime import datetime, timedelta, timezone

from app.auth.jwt import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    decode_access_token,
    get_user_id_from_token,
)

# CRIAÇÃO DE TOKENS

def test_create_access_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    assert isinstance(token, str)
    assert len(token) > 0


def test_created_token_contains_valid_payload(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert isinstance(payload, dict)
    assert payload["sub"] == str(user_on_db.id)
    assert isinstance(payload["exp"], int)


def test_created_token_has_future_expiration(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert payload["exp"] > datetime.now(timezone.utc).timestamp()

# DECODIFICAÇÃO DE TOKENS

def test_decode_access_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    payload = decode_access_token(token)

    assert isinstance(payload, dict)
    assert payload["sub"] == str(user_on_db.id)
    assert "exp" in payload


def test_decode_expired_token():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with pytest.raises(ExpiredSignatureError):
        decode_access_token(token)


def test_decode_malformed_token():
    token = "token.invalido.qualquer"

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_decode_tampered_token():
    token = create_access_token("test-user")

    header, payload, signature = token.split(".")

    tampered_signature = (
        ("A" if signature[0] != "A" else "B") + signature[1:]
    )

    tampered_token = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(InvalidTokenError):
        decode_access_token(tampered_token)


def test_decode_token_signed_with_wrong_secret():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }

    token = jwt.encode(
        payload,
        "wrong-secret-key-that-is-at-least-32-bytes",
        algorithm=ALGORITHM,
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_decode_token_with_unsupported_algorithm():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm="HS384",
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


# EXTRAÇÃO DO ID DO USUÁRIO

def test_get_user_id_from_token(user_on_db):
    token = create_access_token(user_id=user_on_db.id)

    user_id = get_user_id_from_token(token)

    assert user_id == str(user_on_db.id)


def test_get_user_id_from_expired_token():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with pytest.raises(ValueError, match="Token expirado"):
        get_user_id_from_token(token)


def test_get_user_id_from_invalid_token():
    token = "token.invalido.qualquer"

    with pytest.raises(ValueError, match="Token inválido"):
        get_user_id_from_token(token)


def test_get_user_id_from_tampered_token():
    token = create_access_token("test-user")

    header, payload, signature = token.split(".")

    tampered_signature = (
        ("A" if signature[0] != "A" else "B") + signature[1:]
    )

    tampered_token = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(ValueError, match="Token inválido"):
        get_user_id_from_token(tampered_token)


def test_get_user_id_from_token_without_sub():
    payload = {
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with pytest.raises(
        ValueError,
        match="Token sem identificador de usuário",
    ):
        get_user_id_from_token(token)

