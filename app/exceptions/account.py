from app.exceptions.base import AuthorizationError, ConflictError, NotFoundError


class AccountNotFoundError(NotFoundError):
    code = "ACCOUNT_NOT_FOUND"
    default_message = "Conta não encontrada"


class AccountAlreadyExistsError(ConflictError):
    code = "ACCOUNT_ALREADY_EXISTS"
    default_message = "Conta já existe"


class AccountOwnershipError(AuthorizationError):
    code = "ACCOUNT_OWNERSHIP_REQUIRED"
    default_message = "Você não tem permissão para acessar esta conta."


class AccountHasBalanceError(ConflictError):
    code = "ACCOUNT_HAS_BALANCE"
    default_message = "A conta ainda possui saldo."
