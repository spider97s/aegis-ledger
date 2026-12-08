from decimal import Decimal
from uuid import uuid4

from app.core.idempotency import (
    generate_request_hash,
    generate_transaction_hash,
)


def test_generate_request_hash():
    payload = {"amount": "100"}

    result = generate_request_hash(payload)

    assert isinstance(result, str)
    assert len(result) == 64


def test_same_payload_generates_same_hash():
    payload = {"amount": "100"}

    assert generate_request_hash(payload) == generate_request_hash(payload)


def test_different_payload_generates_different_hash():
    assert generate_request_hash({"amount": "100"}) != generate_request_hash(
        {"amount": "200"}
    )


def test_payload_order_does_not_change_hash():
    first_payload = {"amount": "100", "operation": "deposit"}
    second_payload = {"operation": "deposit", "amount": "100"}

    assert generate_request_hash(first_payload) == generate_request_hash(second_payload)


def test_equivalent_decimal_values_generate_same_hash():
    account_id = uuid4()

    first_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=account_id,
        amount=Decimal("100.00"),
    )

    second_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=account_id,
        amount=Decimal("100.0"),
    )

    assert first_hash == second_hash


def test_different_accounts_generate_different_hashes():
    first_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=uuid4(),
        amount=Decimal("100"),
    )

    second_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=uuid4(),
        amount=Decimal("100"),
    )

    assert first_hash != second_hash


def test_different_operations_generate_different_hashes():
    account_id = uuid4()

    first_hash = generate_transaction_hash(
        operation="deposit",
        source_account_id=account_id,
        amount=Decimal("100"),
    )

    second_hash = generate_transaction_hash(
        operation="withdraw",
        source_account_id=account_id,
        amount=Decimal("100"),
    )

    assert first_hash != second_hash


def test_different_destinations_generate_different_hashes():
    account_id = uuid4()

    first_hash = generate_transaction_hash(
        operation="transfer",
        source_account_id=account_id,
        destination_account_id=uuid4(),
        amount=Decimal("100"),
    )

    second_hash = generate_transaction_hash(
        operation="transfer",
        source_account_id=account_id,
        destination_account_id=uuid4(),
        amount=Decimal("100"),
    )

    assert first_hash != second_hash
