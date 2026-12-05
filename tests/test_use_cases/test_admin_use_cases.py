
from types import SimpleNamespace
from unittest.mock import create_autospec
from uuid import uuid4

import pytest
from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from app.types.user_role import UserRole
from app.repository.admin import AdminRepository
from app.use_cases.admin import AdminUseCases


@pytest.fixture
def repository_mock():
    return create_autospec(
        AdminRepository,
        instance=True,
        spec_set=True,
    )


@pytest.fixture
def use_case(repository_mock):
    return AdminUseCases(
        repository=repository_mock
    )


@pytest.fixture
def mock_user():
    return SimpleNamespace(
        id=uuid4(),
        name="Testing",
        role=UserRole.USER,
    )


@pytest.fixture
def mock_account():
    return SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
    )


@pytest.fixture
def mock_transaction():
    return SimpleNamespace(
        id=uuid4(),
    )

# GET USERS


def test_get_users(
    use_case,
    repository_mock,
    mock_user,
):
    repository_mock.get_users.return_value = [
        mock_user
    ]

    result = use_case.get_users()

    assert result == [mock_user]

    repository_mock.get_users.assert_called_once_with(
        offset=0,
        limit=20,
    )


# GET USER

def test_get_user(
    use_case,
    repository_mock,
    mock_user,
):
    repository_mock.get_user_by_id.return_value = (
        mock_user
    )

    result = use_case.get_user(
        user_id=mock_user.id
    )

    assert result is mock_user

    repository_mock.get_user_by_id.assert_called_once_with(
        user_id=mock_user.id
    )


def test_get_nonexistent_user(
    use_case,
    repository_mock,
):
    user_id = uuid4()

    repository_mock.get_user_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        use_case.get_user(user_id=user_id)

    assert exc.value.status_code == (
        status.HTTP_404_NOT_FOUND
    )

    assert exc.value.detail == (
        "Usuário não encontrado."
    )

    repository_mock.get_user_by_id.assert_called_once_with(
        user_id=user_id
    )


# GET ACCOUNTS


def test_get_accounts(
    use_case,
    repository_mock,
    mock_account,
):
    repository_mock.get_accounts.return_value = [
        mock_account
    ]

    result = use_case.get_accounts()

    assert result == [mock_account]

    repository_mock.get_accounts.assert_called_once_with(
        offset=0,
        limit=20,
    )


# GET ACCOUNT

def test_get_account(
    use_case,
    repository_mock,
    mock_account,
):
    repository_mock.get_account_by_id.return_value = (
        mock_account
    )

    result = use_case.get_account(
        account_id=mock_account.id
    )

    assert result is mock_account

    repository_mock.get_account_by_id.assert_called_once_with(
        account_id=mock_account.id
    )


def test_get_nonexistent_account(
    use_case,
    repository_mock,
):
    account_id = uuid4()

    repository_mock.get_account_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        use_case.get_account(
            account_id=account_id
        )

    assert exc.value.status_code == (
        status.HTTP_404_NOT_FOUND
    )

    assert exc.value.detail == (
        "Conta não encontrada."
    )

    repository_mock.get_account_by_id.assert_called_once_with(
        account_id=account_id
    )


# GET TRANSACTIONS

def test_get_transactions(
    use_case,
    repository_mock,
    mock_transaction,
):
    repository_mock.get_transactions.return_value = [
        mock_transaction
    ]

    result = use_case.get_transactions()

    assert result == [mock_transaction]

    repository_mock.get_transactions.assert_called_once_with(
        offset=0,
        limit=20,
    )

# GET TRANSACTION

def test_get_transaction(
    use_case,
    repository_mock,
    mock_transaction,
):
    repository_mock.get_transaction_by_id.return_value = (
        mock_transaction
    )

    result = use_case.get_transaction(
        transaction_id=mock_transaction.id
    )

    assert result is mock_transaction

    repository_mock.get_transaction_by_id.assert_called_once_with(
        transaction_id=mock_transaction.id
    )


def test_get_nonexistent_transaction(
    use_case,
    repository_mock,
):
    transaction_id = uuid4()

    repository_mock.get_transaction_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        use_case.get_transaction(
            transaction_id=transaction_id
        )

    assert exc.value.status_code == (
        status.HTTP_404_NOT_FOUND
    )

    assert exc.value.detail == (
        "Transação não encontrada."
    )

    repository_mock.get_transaction_by_id.assert_called_once_with(
        transaction_id=transaction_id
    )


# EMPTY RESULTS

@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_empty_list(
    use_case,
    repository_mock,
    method_name,
):
    repository_method = getattr(
        repository_mock,
        method_name,
    )

    repository_method.return_value = []

    use_case_method = getattr(
        use_case,
        method_name,
    )

    result = use_case_method()

    assert result == []

    repository_method.assert_called_once_with(
        offset=0,
        limit=20,
    )

# PAGINATION

@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
@pytest.mark.parametrize(
    "offset, limit",
    [
        (0, 1),
        (0, 20),
        (10, 10),
        (20, 20),
        (100, 100),
    ],
)
def test_custom_pagination(
    use_case,
    repository_mock,
    method_name,
    offset,
    limit,
):
    repository_method = getattr(
        repository_mock,
        method_name,
    )

    repository_method.return_value = []

    use_case_method = getattr(
        use_case,
        method_name,
    )

    result = use_case_method(
        offset=offset,
        limit=limit,
    )

    assert result == []

    repository_method.assert_called_once_with(
        offset=offset,
        limit=limit,
    )



# DATABASE EXCEPTIONS

@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_list_database_exception_propagates(
    use_case,
    repository_mock,
    method_name,
):
    repository_method = getattr(
        repository_mock,
        method_name,
    )

    repository_method.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    use_case_method = getattr(
        use_case,
        method_name,
    )

    with pytest.raises(SQLAlchemyError):
        use_case_method()

    repository_method.assert_called_once()


@pytest.mark.parametrize(
    "use_case_method, repository_method, id_field",
    [
        (
            "get_user",
            "get_user_by_id",
            "user_id",
        ),
        (
            "get_account",
            "get_account_by_id",
            "account_id",
        ),
        (
            "get_transaction",
            "get_transaction_by_id",
            "transaction_id",
        ),
    ],
)
def test_get_by_id_database_exception_propagates(
    use_case,
    repository_mock,
    use_case_method,
    repository_method,
    id_field,
):
    resource_id = uuid4()

    repository_function = getattr(
        repository_mock,
        repository_method,
    )

    repository_function.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    use_case_function = getattr(
        use_case,
        use_case_method,
    )

    with pytest.raises(SQLAlchemyError):
        use_case_function(
            **{id_field: resource_id}
        )

    repository_function.assert_called_once_with(
        **{id_field: resource_id}
    )
