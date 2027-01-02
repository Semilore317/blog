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


def test_settings_load_release_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLOG_API_RELEASE_API_KEY", "test-secret")

    settings = Settings()

    assert settings.release_api_key is not None
    assert settings.release_api_key.get_secret_value() == "test-secret"


def test_release_api_key_is_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BLOG_API_RELEASE_API_KEY", raising=False)

    settings = Settings()

    assert settings.release_api_key is None


def test_settings_load_google_oauth_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BLOG_API_GOOGLE_CLIENT_ID", "google-client-id")
    monkeypatch.setenv("BLOG_API_GOOGLE_CLIENT_SECRET", "google-client-secret")

    settings = Settings()

    assert settings.google_client_id == "google-client-id"
    assert settings.google_client_secret is not None
    assert settings.google_client_secret.get_secret_value() == "google-client-secret"


def test_settings_load_github_oauth_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BLOG_API_GITHUB_CLIENT_ID", "github-client-id")
    monkeypatch.setenv("BLOG_API_GITHUB_CLIENT_SECRET", "github-client-secret")

    settings = Settings()

    assert settings.github_client_id == "github-client-id"
    assert settings.github_client_secret is not None
    assert settings.github_client_secret.get_secret_value() == "github-client-secret"


def test_settings_load_oauth_security_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "BLOG_API_OAUTH_TRANSACTION_ENCRYPTION_KEY",
        "test-encryption-key",
    )
    monkeypatch.setenv(
        "BLOG_API_OAUTH_REDIRECT_BASE_URL",
        "https://blog.example.com",
    )

    settings = Settings()

    assert settings.oauth_transaction_encryption_key is not None
    assert settings.oauth_transaction_encryption_key.get_secret_value() == "test-encryption-key"
    assert settings.oauth_redirect_base_url == "https://blog.example.com"


def test_oauth_settings_are_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "GITHUB_CLIENT_ID",
        "GITHUB_CLIENT_SECRET",
        "OAUTH_TRANSACTION_ENCRYPTION_KEY",
        "OAUTH_REDIRECT_BASE_URL",
    ):
        monkeypatch.delenv(f"BLOG_API_{name}", raising=False)

    settings = Settings()

    assert settings.google_client_id is None
    assert settings.google_client_secret is None
    assert settings.github_client_id is None
    assert settings.github_client_secret is None
    assert settings.oauth_transaction_encryption_key is None
    assert settings.oauth_redirect_base_url is None
