"""Tradução de erros técnicos da SQLAlchemy; não controla a transação."""

from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError, TimeoutError

from app.exceptions.infrastructure import (
    DatabaseError,
    DatabaseTimeoutError,
    DatabaseUnavailableError,
    DataIntegrityError,
)


def translate_database_error(exc: SQLAlchemyError) -> DatabaseError:
    if isinstance(exc, IntegrityError):
        # Apenas quem conhece a constraint específica deve traduzir para 409.
        return DataIntegrityError()
    if isinstance(exc, TimeoutError):
        return DatabaseTimeoutError()
    if isinstance(exc, DBAPIError):
        # PostgreSQL/psycopg 3 (sqlstate) e psycopg2 (pgcode).
        sqlstate = getattr(exc.orig, "sqlstate", None) or getattr(
            exc.orig, "pgcode", None
        )
        if exc.connection_invalidated or (
            isinstance(sqlstate, str)
            and (sqlstate.startswith("08") or sqlstate in {"57P01", "57P02", "57P03"})
        ):
            return DatabaseUnavailableError()
    # OperationalError também pode ser um erro de SQL/configuração, não
    # necessariamente indisponibilidade. Não retornar 503 indiscriminadamente.
    return DatabaseError()
