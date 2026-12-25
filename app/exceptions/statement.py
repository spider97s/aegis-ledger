from app.exceptions.base import BusinessRuleError, InfrastructureError, NotFoundError


class InvalidStatementPeriodError(BusinessRuleError):
    code = "INVALID_STATEMENT_PERIOD"
    default_message = "O período informado é inválido."


class StatementGenerationError(InfrastructureError):
    code = "STATEMENT_GENERATION_ERROR"


class StatementTransactionsNotFoundError(NotFoundError):
    # Compatibilidade temporária: mantenha enquanto o contrato atual for 404.
    code = "STATEMENT_TRANSACTIONS_NOT_FOUND"
    default_message = "Transações não encontradas"
