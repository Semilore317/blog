import pytest

from blog_api.core.config import LogLevel, Settings


def test_settings_load_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLOG_API_APP_NAME", "Test Blog API")
    monkeypatch.setenv("BLOG_API_ENVIRONMENT", "testing")

    settings = Settings()

    assert settings.app_name == "Test Blog API"
    assert settings.environment == "testing"


def test_settings_load_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLOG_API_LOG_LEVEL", "DEBUG")

    settings = Settings()

    assert settings.log_level is LogLevel.DEBUG
