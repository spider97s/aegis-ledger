from types import SimpleNamespace

import pytest

from app.auth.permissions import require_role
from app.exceptions.auth import InsufficientPermissionsError
from app.types.user_role import UserRole


@pytest.fixture
def user():
    return SimpleNamespace(
        id="user-123",
        role=UserRole.USER,
    )


@pytest.fixture
def admin():
    return SimpleNamespace(
        id="admin-123",
        role=UserRole.ADMIN,
    )


def test_require_role_allows_user_with_permitted_role(user):
    role_checker = require_role(UserRole.USER)

    result = role_checker(current_user=user)

    assert result is user


def test_require_role_allows_admin_with_permitted_role(admin):
    role_checker = require_role(UserRole.ADMIN)

    result = role_checker(current_user=admin)

    assert result is admin


def test_require_role_denies_user_with_unpermitted_role(user):
    role_checker = require_role(UserRole.ADMIN)

    with pytest.raises(InsufficientPermissionsError) as exc:
        role_checker(current_user=user)

    assert exc.value.code == "INSUFFICIENT_PERMISSIONS"
    assert exc.value.message == ("Você não possui permissão para executar esta ação.")


def test_require_role_denies_admin_with_unpermitted_role(admin):
    role_checker = require_role(UserRole.USER)

    with pytest.raises(InsufficientPermissionsError) as exc:
        role_checker(current_user=admin)

    assert exc.value.code == "INSUFFICIENT_PERMISSIONS"


@pytest.mark.parametrize(
    "allowed_roles",
    [
        (UserRole.USER, UserRole.ADMIN),
        (UserRole.ADMIN, UserRole.USER),
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        UserRole.USER,
        UserRole.ADMIN,
    ],
)
def test_require_role_accepts_multiple_roles(allowed_roles, role):
    current_user = SimpleNamespace(role=role)

    role_checker = require_role(*allowed_roles)

    result = role_checker(current_user=current_user)

    assert result is current_user


def test_require_role_denies_when_no_roles_are_allowed(user):
    role_checker = require_role()

    with pytest.raises(InsufficientPermissionsError) as exc:
        role_checker(current_user=user)

    assert exc.value.code == "INSUFFICIENT_PERMISSIONS"
