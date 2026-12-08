import uuid
from decimal import Decimal

import pytest
from fastapi import status
from fastapi.encoders import jsonable_encoder

from app.auth.jwt import create_access_token
from app.repository.transaction import TransactionRepository
from app.types.user_role import UserRole
from app.use_cases.transaction import TransactionUseCase

LIST_ENDPOINTS = [
    "/admin/users",
    "/admin/accounts",
    "/admin/transactions",
]

DETAIL_ENDPOINTS = [
    "/admin/users/{id}",
    "/admin/accounts/{id}",
    "/admin/transactions/{id}",
]

ALL_ENDPOINTS = LIST_ENDPOINTS + DETAIL_ENDPOINTS


@pytest.fixture
def admin_test_transaction_id(db_session, account_on_db):
    """Cria uma movimentação real com a nova assinatura do Use Case."""
    uc = TransactionUseCase(repository=TransactionRepository(db_session=db_session))
    transaction = uc.deposit(
        source_account_id=account_on_db.id,
        amount=Decimal("10.00"),
        user_id=account_on_db.user_id,
        idempotency_key=uuid.uuid4(),
    )
    return transaction.id


# Users


def test_admin_get_users_route(client, admin_auth_headers, user_on_db):
    response = client.get(
        "/admin/users",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert isinstance(data, list)
    assert str(user_on_db.id) in [user["id"] for user in data]


def test_admin_get_user_route(client, admin_auth_headers, user_on_db):
    user_id = jsonable_encoder(user_on_db.id)

    response = client.get(
        f"/admin/users/{user_id}",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["id"] == user_id
    assert data["name"] == user_on_db.name
    assert data["role"] == UserRole.USER.value


def test_admin_get_own_user_route(client, admin_auth_headers, admin_on_db):
    admin_id = jsonable_encoder(admin_on_db.id)

    response = client.get(
        f"/admin/users/{admin_id}",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["id"] == admin_id
    assert data["name"] == admin_on_db.name
    assert data["role"] == UserRole.ADMIN.value


# Accounts


def test_admin_get_accounts_route(client, admin_auth_headers, account_on_db):
    response = client.get(
        "/admin/accounts",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert isinstance(data, list)
    assert str(account_on_db.id) in [account["id"] for account in data]


def test_admin_get_account_route(
    client,
    admin_auth_headers,
    admin_on_db,
    account_on_db,
):
    account_id = jsonable_encoder(account_on_db.id)

    # Garante que a conta pertence a outro usuário.
    assert account_on_db.user_id != admin_on_db.id

    response = client.get(
        f"/admin/accounts/{account_id}",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["id"] == account_id


# Transactions


def test_admin_get_transactions_route(
    client,
    admin_auth_headers,
    admin_test_transaction_id,
):
    response = client.get(
        "/admin/transactions",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert isinstance(data, list)
    assert str(admin_test_transaction_id) in [transaction["id"] for transaction in data]


def test_admin_get_transaction_route(
    client,
    admin_auth_headers,
    admin_test_transaction_id,
):
    response = client.get(
        f"/admin/transactions/{admin_test_transaction_id}",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["id"] == str(admin_test_transaction_id)


# Authentication


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_admin_route_without_authentication(client, endpoint):
    response = client.get(endpoint.format(id=uuid.uuid4()))

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_admin_route_with_invalid_token(client, endpoint):
    response = client.get(
        endpoint.format(id=uuid.uuid4()),
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_admin_route_with_nonexistent_user_token(client, endpoint):
    token = create_access_token(user_id=uuid.uuid4())

    response = client.get(
        endpoint.format(id=uuid.uuid4()),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "Credenciais inválidas."
    assert response.headers["WWW-Authenticate"] == "Bearer"


# Authorization


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_admin_route_without_permission(
    client,
    regular_user_auth_headers,
    endpoint,
):
    response = client.get(
        endpoint.format(id=uuid.uuid4()),
        headers=regular_user_auth_headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.parametrize(
    "endpoint, fixture_name",
    [
        ("/admin/users", "user_on_db"),
        ("/admin/accounts", "account_on_db"),
        ("/admin/transactions", "admin_test_transaction_id"),
    ],
)
def test_regular_user_cannot_access_own_admin_resource(
    client,
    regular_user_auth_headers,
    request,
    endpoint,
    fixture_name,
):
    resource = request.getfixturevalue(fixture_name)
    resource_id = getattr(resource, "id", resource)

    response = client.get(
        f"{endpoint}/{resource_id}",
        headers=regular_user_auth_headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_admin_route_after_role_revocation(
    db_session,
    client,
    admin_on_db,
    admin_auth_headers,
):
    response = client.get(
        "/admin/users",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    try:
        admin_on_db.role = UserRole.USER
        db_session.commit()

        response = client.get(
            "/admin/users",
            headers=admin_auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    finally:
        admin_on_db.role = UserRole.ADMIN
        db_session.commit()


def test_admin_route_after_role_promotion(
    db_session,
    client,
    user_on_db,
    regular_user_auth_headers,
):
    response = client.get(
        "/admin/users",
        headers=regular_user_auth_headers,
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

    try:
        user_on_db.role = UserRole.ADMIN
        db_session.commit()

        response = client.get(
            "/admin/users",
            headers=regular_user_auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK

    finally:
        user_on_db.role = UserRole.USER
        db_session.commit()


# Resource validation


@pytest.mark.parametrize(
    "endpoint, expected_detail",
    [
        ("/admin/users/{id}", "Usuário não encontrado."),
        ("/admin/accounts/{id}", "Conta não encontrada."),
        ("/admin/transactions/{id}", "Transação não encontrada."),
    ],
)
def test_admin_get_nonexistent_resource(
    client,
    admin_auth_headers,
    endpoint,
    expected_detail,
):
    response = client.get(
        endpoint.format(id=uuid.uuid4()),
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["detail"] == expected_detail


@pytest.mark.parametrize("endpoint", DETAIL_ENDPOINTS)
def test_admin_get_resource_invalid_id(
    client,
    admin_auth_headers,
    endpoint,
):
    response = client.get(
        endpoint.format(id="invalid-uuid"),
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


# Pagination


@pytest.mark.parametrize("endpoint", LIST_ENDPOINTS)
def test_admin_default_pagination(client, admin_auth_headers, endpoint):
    response = client.get(
        endpoint,
        headers=admin_auth_headers,
    )

    explicit_response = client.get(
        endpoint,
        params={"offset": 0, "limit": 20},
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK
    assert explicit_response.status_code == status.HTTP_200_OK

    assert len(response.json()) <= 20
    assert response.json() == explicit_response.json()


@pytest.mark.parametrize(
    "endpoint, fixture_name",
    [
        ("/admin/users", "user_on_db"),
        ("/admin/accounts", "account_on_db"),
        ("/admin/transactions", "admin_test_transaction_id"),
    ],
)
@pytest.mark.parametrize("limit", [1, 20, 100])
def test_admin_pagination_limit(
    client,
    admin_auth_headers,
    request,
    endpoint,
    fixture_name,
    limit,
):
    request.getfixturevalue(fixture_name)

    response = client.get(
        endpoint,
        params={"limit": limit},
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK
    assert 0 < len(response.json()) <= limit


@pytest.mark.parametrize("endpoint", LIST_ENDPOINTS)
def test_admin_pagination_offset(client, admin_auth_headers, endpoint):
    full_response = client.get(
        endpoint,
        params={"offset": 0, "limit": 100},
        headers=admin_auth_headers,
    )

    paginated_response = client.get(
        endpoint,
        params={"offset": 1, "limit": 1},
        headers=admin_auth_headers,
    )

    assert full_response.status_code == status.HTTP_200_OK
    assert paginated_response.status_code == status.HTTP_200_OK

    assert paginated_response.json() == full_response.json()[1:2]


@pytest.mark.parametrize("endpoint", LIST_ENDPOINTS)
def test_admin_pagination_empty_result(
    client,
    admin_auth_headers,
    endpoint,
):
    response = client.get(
        endpoint,
        params={"offset": 1_000_000},
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


@pytest.mark.parametrize("endpoint", LIST_ENDPOINTS)
@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"offset": "invalid"},
        {"limit": 0},
        {"limit": -1},
        {"limit": 101},
        {"limit": "invalid"},
    ],
)
def test_admin_invalid_pagination(
    client,
    admin_auth_headers,
    endpoint,
    params,
):
    response = client.get(
        endpoint,
        params=params,
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


# Sensitive data


def test_admin_users_route_does_not_expose_sensitive_data(
    client,
    admin_auth_headers,
    user_on_db,
):
    response = client.get(
        "/admin/users",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert len(data) > 0

    for user in data:
        assert set(user.keys()) == {"id", "name", "role"}

    assert user_on_db.password not in response.text


def test_admin_user_route_does_not_expose_sensitive_data(
    client,
    admin_auth_headers,
    user_on_db,
):
    response = client.get(
        f"/admin/users/{user_on_db.id}",
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert set(data.keys()) == {"id", "name", "role"}
    assert user_on_db.password not in response.text


# HTTP methods


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_admin_route_method_not_allowed(
    client,
    admin_auth_headers,
    endpoint,
    method,
):
    response = client.request(
        method,
        endpoint.format(id=uuid.uuid4()),
        headers=admin_auth_headers,
    )

    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
