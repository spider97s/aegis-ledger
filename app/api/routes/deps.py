from decouple import config

from app.db.connection import Session

TEST_MODE = config("TEST_MODE", default=False, cast=bool)


def get_db_session():
    # O context manager fecha a sessão e desfaz uma transação ainda aberta.
    # O commit/rollback explícito das escritas continua na camada proprietária.
    with Session() as session:
        yield session
