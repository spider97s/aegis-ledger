from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import IdempotencyKey


class IdempotencyRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def reserve(
        self,
        *,
        key: UUID,
        user_id: UUID,
        operation: str,
        request_hash: str,
    ) -> bool:

        # recurso INSERT ... ON CONFLICT do Postgre para realizar a reserva atômica da chave
        # lógica de tudo ou nada, ou são conclu[idas com sucesso ou nenhuma delas é aplicada
        stmt = (
            insert(IdempotencyKey)
            .values(
                key=key,
                user_id=user_id,
                operation=operation,
                request_hash=request_hash,
            )
            .on_conflict_do_nothing(constraint="uq_idempotency_user_operation_key")
            .returning(IdempotencyKey.id)
        )

        result = self.db_session.execute(stmt)

        return result.scalar_one_or_none() is not None

    def get(
        self,
        *,
        key: UUID,
        user_id: UUID,
        operation: str,
    ) -> IdempotencyKey | None:

        stmt = select(IdempotencyKey).where(
            IdempotencyKey.key == key,
            IdempotencyKey.user_id == user_id,
            IdempotencyKey.operation == operation,
        )

        return self.db_session.execute(stmt).scalar_one_or_none()

    def complete(
        self,
        *,
        record: IdempotencyKey,
        response_body: dict,
        status_code: int,
    ) -> None:

        record.response_body = response_body
        record.status_code = status_code
        record.completed_at = datetime.now(UTC)

        self.db_session.flush()
