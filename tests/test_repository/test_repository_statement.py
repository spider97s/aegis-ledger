import pytest

from unittest.mock import Mock
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.sql import operators

from app.repository.statement import StatementRepository
from app.db.models import Transaction as TransactionModel


@pytest.fixture
def repository():
    db_session = Mock()
    query = Mock()

    db_session.query.return_value = query
    query.filter.return_value = query
    query.order_by.return_value = query

    rep = StatementRepository(db_session=db_session)

    return rep, db_session, query


def assert_ordering(query):
    query.order_by.assert_called_once()

    order_expr = query.order_by.call_args.args[0]

    assert order_expr.element.name == "created_at"
    assert order_expr.modifier is operators.desc_op


def test_get_account_transactions_without_filters(repository):
    rep, db_session, query = repository

    account_id = uuid4()
    expected = [Mock(), Mock()]

    query.all.return_value = expected

    result = rep.get_account_transactions(
        account_id=account_id
    )

    assert result == expected

    db_session.query.assert_called_once_with(TransactionModel)

    # Filtro inicial: conta de origem ou destino
    assert query.filter.call_count == 1

    assert_ordering(query)

    query.all.assert_called_once()


@pytest.mark.parametrize(
    "filters, expected_filter_calls",
    [
        (
            {
                "start_date": datetime(
                    2026, 1, 1, tzinfo=timezone.utc
                )
            },
            2
        ),
        (
            {
                "end_date": datetime(
                    2026, 12, 31, tzinfo=timezone.utc
                )
            },
            2
        ),
        (
            {"type": "DEPOSIT"},
            2
        ),
        (
            {
                "start_date": datetime(
                    2026, 1, 1, tzinfo=timezone.utc
                ),
                "end_date": datetime(
                    2026, 12, 31, tzinfo=timezone.utc
                ),
                "type": "DEPOSIT"
            },
            4
        ),
    ]
)
def test_get_account_transactions_with_filters(
    repository,
    filters,
    expected_filter_calls
):
    rep, db_session, query = repository

    account_id = uuid4()
    expected = [Mock(), Mock()]

    query.all.return_value = expected

    result = rep.get_account_transactions(
        account_id=account_id,
        **filters
    )

    assert result == expected

    assert query.filter.call_count == expected_filter_calls

    assert_ordering(query)

    query.all.assert_called_once()


def test_get_account_transactions_not_found(repository):
    rep, db_session, query = repository

    query.all.return_value = []

    with pytest.raises(HTTPException) as exc:
        rep.get_account_transactions(
            account_id=uuid4()
        )

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    assert exc.value.detail == "Nenhuma transação encontrada"

    query.all.assert_called_once()

    assert_ordering(query)
