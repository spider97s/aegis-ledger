from app.exceptions.base import BusinessRuleError, ConflictError, NotFoundError


class UserNotFoundError(NotFoundError):
    code = "USER_NOT_FOUND"
    default_message = "Usuário não encontrado."


class UserAlreadyExistsError(ConflictError):
    code = "USER_ALREADY_EXISTS"
    default_message = "Usuário já existe."


class CPFAlreadyRegisteredError(UserAlreadyExistsError):
    code = "CPF_ALREADY_REGISTERED"
    default_message = "CPF já cadastrado."


class InvalidCPFError(BusinessRuleError):
    code = "INVALID_CPF"
    default_message = "CPF inválido."


class UserHasActiveAccountsError(ConflictError):
    code = "USER_HAS_ACTIVE_ACCOUNTS"
    default_message = "O usuário possui contas ativas."
