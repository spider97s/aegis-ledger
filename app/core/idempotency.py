import hashlib
import json
from decimal import Decimal
from uuid import UUID

# arquivo responsável pelas funções reutilizáveis de idempotência
# sem depender diretamente do fastAPI ou SQLAlchemy


def generate_request_hash(payload: dict) -> str:
    serialized_payload = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(serialized_payload.encode("utf-8")).hexdigest()


def generate_transaction_hash(
    *,
    operation: str,
    source_account_id: UUID,
    amount: Decimal,
    destination_account_id: UUID | None = None,
) -> str:
    payload = {
        "operation": operation,
        "source_account_id": str(source_account_id),
        "destination_account_id": (
            str(destination_account_id) if destination_account_id is not None else None
        ),
        "amount": format(
            amount.normalize(), "f"
        ),  # normalizar para evitar gerar hashes diferentes para operações equivlantes (100.00, 100.0, 100, são financeiramente equivalentes)
    }

    return generate_request_hash(payload)
