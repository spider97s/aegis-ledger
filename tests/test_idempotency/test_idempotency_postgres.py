from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.config.settings import settings
from app.db.base import Base
from app.db.models import Account, IdempotencyKey, Transaction, User
from app.exceptions.account import AccountOwnershipError
from app.exceptions.idempotency import IdempotencyConflictError
from app.exceptions.transaction import InsufficientBalanceError
from app.repository.idempotency import IdempotencyRepository
from app.repository.transaction import TransactionRepository
from app.use_cases.transaction import TransactionUseCase

# apenas em camada de testes (PostgreSQL de testes)


@pytest.fixture
def isolated_bank():
    if not settings.TEST_MODE:
        pytest.fail("Os testes de idempotência exigem TEST_MODE=True")

    url = str(settings.DB_URL_TEST)

    engine = create_engine(
        url,
        isolation_level="READ COMMITTED",
    )
    schema = f"idem_test_{uuid4().hex}"
    try:
        with engine.begin() as conn:
            conn.execute(CreateSchema(schema))
        test_engine = engine.execution_options(schema_translate_map={None: schema})
        Base.metadata.create_all(test_engine)

        with Session(test_engine) as session:
            user = User(name="Tester", cpf="11111111111", password="test-only")
            another_user = User(name="Other", cpf="22222222222", password="test-only")
            session.add_all([user, another_user])
            session.flush()
            a = Account(name="A", balance=Decimal("1000"), user_id=user.id)
            b = Account(name="B", balance=Decimal("1000"), user_id=user.id)
            c = Account(name="C", balance=Decimal("1000"), user_id=another_user.id)
            session.add_all([a, b, c])
            session.flush()
            bank = (test_engine, user.id, a.id, b.id, another_user.id, c.id)
            session.commit()
        yield bank
    finally:
        with engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True, if_exists=True))
        engine.dispose()


def execute(
    bank, operation, key, *, amount="100", source=None, destination=None, user=None
):
    engine, user_id, a, b, _, _ = bank
    with Session(engine) as session:
        uc = TransactionUseCase(TransactionRepository(session))
        kwargs = {
            "source_account_id": source or a,
            "amount": Decimal(amount),
            "user_id": user or user_id,
            "idempotency_key": key,
        }
        if operation == "transfer":
            kwargs["destination_account_id"] = destination or b
        response = getattr(uc, operation)(**kwargs)
        return response.model_dump(mode="json"), uc.replayed


def state(bank):
    engine, _, a, b, _, _ = bank
    with Session(engine) as session:
        return (
            session.get(Account, a).balance,
            session.get(Account, b).balance,
            session.scalar(select(func.count()).select_from(Transaction)),
            session.scalar(select(func.count()).select_from(IdempotencyKey)),
        )


@pytest.mark.parametrize(
    "operation, balances",
    [("deposit", (1100, 1000)), ("withdraw", (900, 1000)), ("transfer", (900, 1100))],
)
def test_replay(isolated_bank, operation, balances):
    key = uuid4()
    first, replayed_first = execute(isolated_bank, operation, key)
    retry, replayed_retry = execute(isolated_bank, operation, key, amount="100.00")
    assert not replayed_first
    assert replayed_retry
    assert first == retry
    assert state(isolated_bank) == (*balances, 1, 1)


def test_key_conflict(isolated_bank):
    key = uuid4()
    execute(isolated_bank, "deposit", key)
    with pytest.raises(IdempotencyConflictError) as exc:
        execute(isolated_bank, "deposit", key, amount="200")
    assert exc.value.code == "IDEMPOTENCY_CONFLICT"
    assert state(isolated_bank) == (1100, 1000, 1, 1)


def test_key_scoped_to_user_and_operation(isolated_bank):
    _, _, _, _, other_user, other_account = isolated_bank
    key = uuid4()
    execute(isolated_bank, "deposit", key)
    execute(isolated_bank, "withdraw", key)
    execute(isolated_bank, "deposit", key, source=other_account, user=other_user)
    assert state(isolated_bank) == (1000, 1000, 3, 3)


def test_rollback_and_retry(isolated_bank, monkeypatch):
    key = uuid4()

    def fail(*args, **kwargs):
        raise RuntimeError("Falha depois do flush financeiro")

    with monkeypatch.context() as patch:
        patch.setattr(IdempotencyRepository, "complete", fail)
        with pytest.raises(RuntimeError):
            execute(isolated_bank, "transfer", key)

    assert state(isolated_bank) == (1000, 1000, 0, 0)
    execute(isolated_bank, "transfer", key)
    assert state(isolated_bank) == (900, 1100, 1, 1)


def test_insufficient_balance_can_retry(isolated_bank):
    key = uuid4()
    with pytest.raises(InsufficientBalanceError) as exc:
        execute(isolated_bank, "withdraw", key, amount="1100")
    assert exc.value.code == "INSUFFICIENT_BALANCE"
    assert state(isolated_bank) == (1000, 1000, 0, 0)
    execute(isolated_bank, "deposit", uuid4(), amount="200")
    execute(isolated_bank, "withdraw", key, amount="1100")
    assert state(isolated_bank) == (100, 1000, 2, 2)


def test_unauthorized_operation_rolls_back(isolated_bank):
    _, _, _, _, other_user, _ = isolated_bank
    with pytest.raises(AccountOwnershipError):
        execute(isolated_bank, "deposit", uuid4(), user=other_user)
    assert state(isolated_bank) == (1000, 1000, 0, 0)


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_deposits(isolated_bank, same_key):
    key = uuid4()
    barrier = Barrier(2)

    def worker(index):
        barrier.wait(timeout=10)
        return execute(
            isolated_bank, "deposit", key if same_key or index == 0 else uuid4()
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, range(2)))

    if same_key:
        assert results[0][0] == results[1][0]
        assert sorted(result[1] for result in results) == [False, True]
        assert state(isolated_bank) == (1100, 1000, 1, 1)
    else:
        assert results[0][0]["id"] != results[1][0]["id"]
        assert state(isolated_bank) == (1200, 1000, 2, 2)


def test_opposite_transfers(isolated_bank):
    _, _, a, b, _, _ = isolated_bank
    barrier = Barrier(2)

    def worker(pair):
        barrier.wait(timeout=10)
        return execute(
            isolated_bank, "transfer", uuid4(), source=pair[0], destination=pair[1]
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(worker, [(a, b), (b, a)]))
    assert state(isolated_bank) == (1000, 1000, 2, 2)


def test_http_contract(isolated_bank):
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.routes.deps import get_db_session
    from app.api.routes.exception_handlers import register_exception_handlers
    from app.api.routes.transaction_routes import router
    from app.auth.deps import get_current_user

    engine, user_id, a, _, _, _ = isolated_bank
    api = FastAPI()
    register_exception_handlers(api)
    api.include_router(router)

    def override_session():
        with Session(engine) as session:
            yield session

    api.dependency_overrides[get_db_session] = override_session
    api.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)

    path = f"/transaction/deposit/{a}"
    body = {
        "source_account_id": str(a),
        "destination_account_id": None,
        "amount": "100.00",
    }
    key = str(uuid4())
    headers = {"Idempotency-Key": key}

    with TestClient(api) as client:
        assert client.post(path, json=body).status_code == 422
        assert (
            client.post(
                path, json=body, headers={"Idempotency-Key": "invalid"}
            ).status_code
            == 422
        )
        first = client.post(path, json=body, headers=headers)
        retry = client.post(path, json=body, headers=headers)
        conflict = client.post(path, json=body | {"amount": "200"}, headers=headers)

    assert first.status_code == retry.status_code == 200
    assert first.json() == retry.json()
    assert "Idempotency-Replayed" not in first.headers
    assert retry.headers["Idempotency-Replayed"] == "true"
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert conflict.headers["content-type"].startswith("application/problem+json")
    assert state(isolated_bank) == (1100, 1000, 1, 1)
