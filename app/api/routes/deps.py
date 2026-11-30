from decouple import config

from app.db.connection import Session

TEST_MODE = config("TEST_MODE", default=False, cast=bool)


def get_db_session():
    try:
        session = Session()
        yield session

    finally:
        session.close()
