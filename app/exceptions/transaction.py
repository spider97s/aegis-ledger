from app.exceptions.account import AccountNotFoundError
from app.exceptions.base import BusinessRuleError, NotFoundError


class TransactionNotFoundError(NotFoundError):
    code = "TRANSACTION_NOT_FOUND"
    default_message = "Transação não encontrada."


class InsufficientBalanceError(BusinessRuleError):
    code = "INSUFFICIENT_BALANCE"
    default_message = "Saldo indisponível"


class InvalidTransactionAmountError(BusinessRuleError):
    code = "INVALID_TRANSACTION_AMOUNT"
    default_message = "Valor da transação inválido."


class InvalidDestinationAccountError(BusinessRuleError):
    code = "INVALID_DESTINATION_ACCOUNT"
    default_message = "Conta de destino obrigatória"


class SameAccountTransferError(BusinessRuleError):
    code = "SAME_ACCOUNT_TRANSFER"
    default_message = "A conta de origem e a conta de destino devem ser diferentes."


class SourceAccountNotFoundError(AccountNotFoundError):
    code = "SOURCE_ACCOUNT_NOT_FOUND"
    default_message = "Conta de origem não existe"


class DestinationAccountNotFoundError(AccountNotFoundError):
    code = "DESTINATION_ACCOUNT_NOT_FOUND"
    default_message = "Conta de destino não existe"
