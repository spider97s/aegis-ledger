
import pytest

from app.types.user_role import UserRole


def test_user_role_values():
    assert UserRole.USER.value == "USER"
    assert UserRole.ADMIN.value == "ADMIN"


@pytest.mark.parametrize(
    "role",
    [
        UserRole.USER,
        UserRole.ADMIN,
    ],
)
def test_user_role_is_string_enum(role):
    assert isinstance(role, str)


def test_user_role_members():
    assert set(UserRole.__members__.keys()) == {
        "USER",
        "ADMIN",
    }


def test_user_role_from_string():
    assert UserRole("USER") == UserRole.USER
    assert UserRole("ADMIN") == UserRole.ADMIN


def test_user_role_invalid_value():
    with pytest.raises(ValueError):
        UserRole("INVALID")
