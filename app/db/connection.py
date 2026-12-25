from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import settings

engine = create_engine(
    settings.DATABASE_URL, pool_pre_ping=True, echo=False, hide_parameters=True
)

Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
