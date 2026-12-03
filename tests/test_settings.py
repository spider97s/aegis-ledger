import pytest
from pydantic import SecretStr

from app.config.settings import Settings

@pytest.fixture
def settings_config():
    return Settings(
        DB_URL="postgresql://user:password@localhost/main",
        DB_URL_TEST="postgresql://user:password@localhost/main_test",
        TEST_MODE=False,
        SECRET_KEY=SecretStr("test-secret"),
        REDIS_URL="redis://localhost:6379",
    )


def test_database_url_production_mode(settings_config):
    assert settings_config.DATABASE_URL == settings_config.DB_URL


def test_database_url_test_mode(settings_config):
    settings_config.TEST_MODE = True

    assert settings_config.DATABASE_URL == settings_config.DB_URL_TEST


def test_database_url_test_mode_without_test_url(settings_config):
    settings_config.TEST_MODE = True
    settings_config.DB_URL_TEST = None

    with pytest.raises(
        ValueError,
        match="DB_URL_TEST não foi configurada."
    ):
        settings_config.DATABASE_URL


def test_database_url_empty_test_url(settings_config):
    settings_config.TEST_MODE = True
    settings_config.DB_URL_TEST = ""

    with pytest.raises(
        ValueError,
        match="DB_URL_TEST não foi configurada."
    ):
        settings_config.DATABASE_URL
