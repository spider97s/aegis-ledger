from decouple import config
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import settings

engine = create_engine(settings.DB_URL, pool_pre_ping=True, echo=False)

Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)