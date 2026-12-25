import unittest

try:
    from sqlalchemy.exc import IntegrityError, OperationalError, TimeoutError
except ModuleNotFoundError:
    IntegrityError = None

from app.exceptions.infrastructure import (
    DatabaseError,
    DatabaseTimeoutError,
    DatabaseUnavailableError,
    DataIntegrityError,
)


@unittest.skipIf(IntegrityError is None, "SQLAlchemy indisponível")
class TestDatabaseErrors(unittest.TestCase):
    def test_integrity(self):
        from app.core.database_errors import translate_database_error
        exc = IntegrityError("sql", {}, Exception("unique"))
        self.assertIsInstance(translate_database_error(exc), DataIntegrityError)

    def test_pool_timeout(self):
        from app.core.database_errors import translate_database_error
        self.assertIsInstance(
            translate_database_error(TimeoutError("pool")),
            DatabaseTimeoutError,
        )

    def test_unavailable_by_connection(self):
        from app.core.database_errors import translate_database_error
        exc = OperationalError("sql", {}, Exception("connection"), connection_invalidated=True)
        self.assertIsInstance(translate_database_error(exc), DatabaseUnavailableError)

    def test_other_operational_error_remains_internal(self):
        from app.core.database_errors import translate_database_error
        exc = OperationalError("sql", {}, Exception("other"))
        self.assertIs(type(translate_database_error(exc)), DatabaseError)

    def test_postgres_shutdown(self):
        from app.core.database_errors import translate_database_error

        class DriverError(Exception):
            sqlstate = "57P01"

        exc = OperationalError("sql", {}, DriverError())
        self.assertIsInstance(translate_database_error(exc), DatabaseUnavailableError)
