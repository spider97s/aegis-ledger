
from uuid import UUID, uuid4

import pytest

from app.db.models import Account as AccountModel
from app.db.models import Transaction as TransactionModel
from app.db.models import User as UserModel
from app.types.user_role import UserRole
from app.repository.admin import AdminRepository


@pytest.fixture
def repository(db_session):
    return AdminRepository(db_session=db_session)


# GET USERS

def test_get_users(
    repository,
    user_on_db,
    admin_on_db,
):
    users = repository.get_users(limit=100)

    user_ids = {user.id for user in users}

    assert isinstance(users, list)
    assert user_on_db.id in user_ids
    assert admin_on_db.id in user_ids

    assert all(
        isinstance(user, UserModel)
        for user in users
    )


def test_get_users_returns_different_roles(
    repository,
    user_on_db,
    admin_on_db,
):
    users = repository.get_users(limit=100)

    roles = {user.role for user in users}

    assert UserRole.USER in roles
    assert UserRole.ADMIN in roles


def test_get_users_ordering(
    repository,
    user_on_db,
    admin_on_db,
):
    users = repository.get_users(limit=100)

    ids = [user.id for user in users]

    assert ids == sorted(ids)


# GET USER BY ID

def test_get_user_by_id(repository, user_on_db):
    user = repository.get_user_by_id(
        user_id=user_on_db.id
    )

    assert user is not None
    assert isinstance(user, UserModel)
    assert user.id == user_on_db.id
    assert user.name == user_on_db.name


def test_get_admin_by_id(repository, admin_on_db):
    user = repository.get_user_by_id(
        user_id=admin_on_db.id
    )

    assert user is not None
    assert user.id == admin_on_db.id
    assert user.role == UserRole.ADMIN


def test_get_nonexistent_user(repository):
    user = repository.get_user_by_id(
        user_id=uuid4()
    )

    assert user is None

# GET ACCOUNTS

def test_get_accounts(repository, account_on_db):
    accounts = repository.get_accounts(limit=100)

    assert isinstance(accounts, list)

    assert account_on_db.id in {
        account.id for account in accounts
    }

    assert all(
        isinstance(account, AccountModel)
        for account in accounts
    )


def test_get_accounts_ordering(
    repository,
    account_on_db,
):
    accounts = repository.get_accounts(limit=100)

    ids = [account.id for account in accounts]

    assert ids == sorted(ids)

# GET ACCOUNT BY ID


def test_get_account_by_id(
    repository,
    account_on_db,
):
    account = repository.get_account_by_id(
        account_id=account_on_db.id
    )

    assert account is not None
    assert isinstance(account, AccountModel)
    assert account.id == account_on_db.id
    assert account.balance == account_on_db.balance
    assert account.user_id == account_on_db.user_id


def test_get_nonexistent_account(repository):
    account = repository.get_account_by_id(
        account_id=uuid4()
    )

    assert account is None


# GET TRANSACTIONS

def test_get_transactions(
    repository,
    admin_test_transaction_id,
):
    transactions = repository.get_transactions(
        limit=100
    )

    transaction_ids = {
        transaction.id
        for transaction in transactions
    }

    assert isinstance(transactions, list)

    assert UUID(admin_test_transaction_id) in (
        transaction_ids
    )

    assert all(
        isinstance(transaction, TransactionModel)
        for transaction in transactions
    )


def test_get_transactions_ordering(
    repository,
    admin_test_transaction_id,
):
    transactions = repository.get_transactions(
        limit=100
    )

    dates = [
        transaction.created_at
        for transaction in transactions
    ]

    assert dates == sorted(dates, reverse=True)

    for previous, current in zip(
        transactions,
        transactions[1:],
    ):
        if previous.created_at == current.created_at:
            assert previous.id <= current.id


# GET TRANSACTION BY ID

def test_get_transaction_by_id(
    repository,
    admin_test_transaction_id,
):
    transaction_id = UUID(admin_test_transaction_id)

    transaction = repository.get_transaction_by_id(
        transaction_id=transaction_id
    )

    assert transaction is not None
    assert isinstance(transaction, TransactionModel)
    assert transaction.id == transaction_id


def test_get_nonexistent_transaction(repository):
    transaction = repository.get_transaction_by_id(
        transaction_id=uuid4()
    )

    assert transaction is None

# PAGINATION

@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_repository_default_pagination(
    repository,
    method_name,
):
    method = getattr(repository, method_name)

    default_result = method()

    explicit_result = method(
        offset=0,
        limit=20,
    )

    assert [item.id for item in default_result] == [
        item.id for item in explicit_result
    ]

    assert len(default_result) <= 20


@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
@pytest.mark.parametrize("limit", [1, 2, 10, 20, 100])
def test_repository_respects_limit(
    repository,
    admin_on_db,
    admin_test_transaction_id,
    method_name,
    limit,
):
    method = getattr(repository, method_name)

    result = method(
        offset=0,
        limit=limit,
    )

    assert 0 < len(result) <= limit


@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_repository_respects_offset(
    repository,
    admin_on_db,
    admin_test_transaction_id,
    method_name,
):
    method = getattr(repository, method_name)

    full_result = method(
        offset=0,
        limit=100,
    )

    paginated_result = method(
        offset=1,
        limit=1,
    )

    expected = full_result[1:2]

    assert [item.id for item in paginated_result] == [
        item.id for item in expected
    ]


@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_repository_offset_out_of_range(
    repository,
    method_name,
):
    method = getattr(repository, method_name)

    result = method(
        offset=1_000_000,
        limit=20,
    )

    assert result == []


@pytest.mark.parametrize(
    "method_name",
    [
        "get_users",
        "get_accounts",
        "get_transactions",
    ],
)
def test_repository_zero_limit(
    repository,
    method_name,
):
    method = getattr(repository, method_name)

    result = method(
        offset=0,
        limit=0,
    )

    assert result == []


def test_repository_pages_do_not_overlap(
    repository,
    user_on_db,
    admin_on_db,
):
    first_page = repository.get_users(
        offset=0,
        limit=1,
    )

    second_page = repository.get_users(
        offset=1,
        limit=1,
    )

    assert len(first_page) == 1
    assert len(second_page) == 1

    assert first_page[0].id != second_page[0].id
