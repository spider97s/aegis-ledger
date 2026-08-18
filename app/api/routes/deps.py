from app.db.connection import Session
from decouple import config

TEST_MODE = config('TEST_MODE', default=False, cast=bool)

def get_db_session():
    try:
        session = Session()
        yield session

    finally:
        session.close()