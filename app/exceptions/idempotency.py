from app.exceptions.base import ConflictError, InfrastructureError


class IdempotencyConflictError(ConflictError):
    code = "IDEMPOTENCY_CONFLICT"
    default_message = "Idempotency-Key já utilizada com dados diferentes"


class IdempotencyInProgressError(ConflictError):
    code = "IDEMPOTENCY_IN_PROGRESS"
    default_message = "Uma operação com esta chave está em andamento."


class IdempotencyStateError(InfrastructureError):
    code = "IDEMPOTENCY_STATE_ERROR"
    default_message = "Erro interno do servidor."


class IdempotencyPersistenceError(InfrastructureError):
    code = "IDEMPOTENCY_PERSISTENCE_ERROR"
    default_message = "Erro interno do servidor."
