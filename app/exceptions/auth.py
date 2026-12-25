from app.exceptions.base import AuthenticationError, AuthorizationError


class InvalidCredentialsError(AuthenticationError):
    code = "INVALID_CREDENTIALS"
    default_message = "Credenciais inválidas."


# O nome não colide com jwt.exceptions.InvalidTokenError.
class InvalidAccessTokenError(AuthenticationError):
    code = "INVALID_ACCESS_TOKEN"
    default_message = "Credenciais inválidas."


class ExpiredTokenError(AuthenticationError):
    code = "EXPIRED_ACCESS_TOKEN"
    default_message = "Credenciais inválidas."


class AuthenticatedUserNotFoundError(AuthenticationError):
    code = "AUTHENTICATED_USER_NOT_FOUND"
    default_message = "Credenciais inválidas."


class InsufficientPermissionsError(AuthorizationError):
    code = "INSUFFICIENT_PERMISSIONS"
    default_message = "Você não tem permissão para realizar esta operação."
