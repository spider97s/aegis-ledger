import pytest
from app.auth.schemas import TokenResponse

def test_token():
    token = TokenResponse(
        acess_token="token qualquer",
        token_type="bearer",
    )

    assert token.model_dump() == {
        'acess_token': 'token qualquer',
        'token_type': 'bearer',
    }

def test_token_invalid():
    with pytest.raises(ValueError):
        token = TokenResponse(
        acess_token=291929394989,
        token_type="bearer",
    )