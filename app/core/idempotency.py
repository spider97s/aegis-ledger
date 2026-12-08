import hashlib
import json
from decimal import Decimal
from uuid import UUID

# arquivo responsável pelas funções reutilizáveis de idempotência
# sem depender diretamente do fastAPI ou SQLAlchemy


def generate_request_hash(payload: dict) -> str:
    serialized = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def generate_transaction_hash(
    *,
    operation: str,
    source_account_id: UUID,
    amount: Decimal,
    destination_account_id: UUID | None = None,
) -> str:
    # O schema valida precisão e escala antes desta chamada.
    return generate_request_hash(
        {
            "operation": operation,
            "source_account_id": str(source_account_id),
            "destination_account_id": (
                str(destination_account_id) if destination_account_id else None
            ),
            "amount": format(amount, ".2f"),
        }
    )
