from collections.abc import Mapping


class ApplicationError(Exception):
    code = "APPLICATION_ERROR"
    default_message = "Não foi possível concluir a operação."

    def __init__(
        self,
        message: str | None = None,
        *,
        details: Mapping[str, object] | None = None,
    ) -> None:
        self.message = self.default_message if message is None else message
        self.details = dict(details) if details is not None else {}
        super().__init__(self.message)


class DomainError(ApplicationError):
    code = "DOMAIN_ERROR"
    default_message = "A operação não pôde ser realizada."


class InfrastructureError(ApplicationError):
    code = "INFRASTRUCTURE_ERROR"
    default_message = "Erro interno do servidor."


class NotFoundError(DomainError):
    code = "RESOURCE_NOT_FOUND"
    default_message = "Recurso não encontrado."


class ConflictError(DomainError):
    code = "RESOURCE_CONFLICT"
    default_message = "A operação conflita com o estado atual do recurso."


class BusinessRuleError(DomainError):
    code = "BUSINESS_RULE_VIOLATION"
    default_message = "A operação viola uma regra de negócio."


class AuthenticationError(DomainError):
    code = "AUTHENTICATION_FAILED"
    default_message = "Credenciais inválidas."


class AuthorizationError(DomainError):
    code = "FORBIDDEN"
    default_message = "Você não tem permissão para realizar esta operação."
