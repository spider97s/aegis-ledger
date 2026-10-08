import pytest
from app.auth.schemas import TokenResponse, TokenPayload

def test_token_response():
    token = TokenResponse(
        access_token="token qualquer",
        token_type="bearer",
    )

    assert token.model_dump() == {
        'access_token': 'token qualquer',
        'token_type': 'bearer',
    }

def test_token_response_invalid():
    with pytest.raises(ValueError):
        token = TokenResponse(
        access_token=291929394989,
        token_type="bearer",
    )

def test_token_payload():
    token_payload = TokenPayload(
        sub="19233710120"
    )

    assert token_payload.model_dump() == {
        "sub": "19233710120"
    }

def test_token_payload_invalid():
    with pytest.raises(ValueError):
        token_payload = TokenPayload(
            sub=19233710120
        )