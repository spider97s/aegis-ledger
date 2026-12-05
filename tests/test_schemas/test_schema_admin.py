from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.schemas.admin import AdminUserOutput
from app.types.user_role import UserRole


@pytest.fixture
def valid_admin_data():
    return {
        "id": uuid4(),
        "name": "Admin Testing",
        "role": UserRole.ADMIN,
    }


def test_create_admin_user_output(valid_admin_data):
    schema = AdminUserOutput(**valid_admin_data)

    assert schema.id == valid_admin_data["id"]
    assert schema.name == valid_admin_data["name"]
    assert schema.role == UserRole.ADMIN


@pytest.mark.parametrize(
    "role",
    [UserRole.USER, UserRole.ADMIN],
)
def test_admin_schema_accepts_valid_roles(
    valid_admin_data,
    role,
):
    valid_admin_data["role"] = role

    schema = AdminUserOutput(**valid_admin_data)

    assert schema.role == role


@pytest.mark.parametrize("role", ["USER", "ADMIN"])
def test_admin_schema_accepts_string_roles(
    valid_admin_data,
    role,
):
    valid_admin_data["role"] = role

    schema = AdminUserOutput(**valid_admin_data)

    assert schema.role == UserRole(role)


@pytest.mark.parametrize(
    "role",
    ["ROOT", "SUPERUSER", "INVALID", "", None, 123],
)
def test_admin_schema_rejects_invalid_roles(
    valid_admin_data,
    role,
):
    valid_admin_data["role"] = role

    with pytest.raises(ValidationError):
        AdminUserOutput(**valid_admin_data)


def test_admin_schema_accepts_uuid_string(valid_admin_data):
    valid_admin_data["id"] = str(valid_admin_data["id"])

    schema = AdminUserOutput(**valid_admin_data)

    assert isinstance(schema.id, UUID)


@pytest.mark.parametrize(
    "invalid_id",
    ["invalid-uuid", "", None, 123],
)
def test_admin_schema_rejects_invalid_uuid(
    valid_admin_data,
    invalid_id,
):
    valid_admin_data["id"] = invalid_id

    with pytest.raises(ValidationError):
        AdminUserOutput(**valid_admin_data)


@pytest.mark.parametrize(
    "field",
    ["id", "name", "role"],
)
def test_admin_schema_requires_fields(
    valid_admin_data,
    field,
):
    valid_admin_data.pop(field)

    with pytest.raises(ValidationError):
        AdminUserOutput(**valid_admin_data)


@pytest.mark.parametrize(
    "invalid_name",
    [None, 123, [], {}],
)
def test_admin_schema_rejects_invalid_name(
    valid_admin_data,
    invalid_name,
):
    valid_admin_data["name"] = invalid_name

    with pytest.raises(ValidationError):
        AdminUserOutput(**valid_admin_data)


def test_admin_schema_from_attributes():
    user = SimpleNamespace(
        id=uuid4(),
        name="Admin Testing",
        role=UserRole.ADMIN,
        cpf="111.444.777-35",
        password="hashed-password",
    )

    schema = AdminUserOutput.model_validate(user)

    assert schema.id == user.id
    assert schema.name == user.name
    assert schema.role == user.role


def test_admin_schema_from_orm(admin_on_db):
    schema = AdminUserOutput.model_validate(admin_on_db)

    assert schema.id == admin_on_db.id
    assert schema.name == admin_on_db.name
    assert schema.role == UserRole.ADMIN


def test_admin_schema_does_not_expose_sensitive_fields(
    valid_admin_data,
):
    valid_admin_data.update(
        {
            "password": "hashed-password",
            "cpf": "111.444.777-35",
            "access_token": "secret-token",
            "refresh_token": "secret-refresh-token",
        }
    )

    schema = AdminUserOutput(**valid_admin_data)

    output = schema.model_dump()

    assert set(output) == {"id", "name", "role"}

    assert "password" not in output
    assert "cpf" not in output
    assert "access_token" not in output
    assert "refresh_token" not in output


def test_admin_schema_json_serialization(valid_admin_data):
    schema = AdminUserOutput(**valid_admin_data)

    output = schema.model_dump(mode="json")

    assert output == {
        "id": str(valid_admin_data["id"]),
        "name": valid_admin_data["name"],
        "role": "ADMIN",
    }


def test_admin_schema_has_from_attributes_enabled():
    assert AdminUserOutput.model_config["from_attributes"] is True
