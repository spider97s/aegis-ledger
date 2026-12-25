from app.exceptions.base import InfrastructureError


class DependencyUnavailableError(InfrastructureError):
    code = "DEPENDENCY_UNAVAILABLE"
    default_message = "Serviço temporariamente indisponível."


class DatabaseError(InfrastructureError):
    code = "DATABASE_ERROR"


class DatabaseUnavailableError(DatabaseError, DependencyUnavailableError):
    code = "DATABASE_UNAVAILABLE"
    default_message = DependencyUnavailableError.default_message


class DatabaseTimeoutError(DatabaseUnavailableError):
    code = "DATABASE_TIMEOUT"


class DataIntegrityError(DatabaseError):
    code = "DATA_INTEGRITY_ERROR"


class CacheError(InfrastructureError):
    code = "CACHE_ERROR"


class RedisUnavailableError(CacheError, DependencyUnavailableError):
    code = "REDIS_UNAVAILABLE"
    default_message = DependencyUnavailableError.default_message
