from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "SistemaBanco"
    ENVIRONMENT: Literal[
        "development",
        "testing",
        "production"
    ] = "development"
    DEBUG: bool = False

    # Database
    DB_URL: str
    DB_URL_TEST: str | None = None
    TEST_MODE: bool = False

    # JWT
    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE: int = 30

    # Logging
    LOG_LEVEL: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    ] = "INFO"

    # Redis
    REDIS_URL : str 
    REDIS_MAX_CONNECTIONS: int = 10

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60

    RATE_LIMIT_FAIL_OPEN : bool = False

    @property
    def DATABASE_URL(self) -> str:

        if self.TEST_MODE:
            if not self.DB_URL_TEST:
                raise ValueError("DB_URL_TEST não foi configurada.")

            return self.DB_URL_TEST

        return self.DB_URL

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
