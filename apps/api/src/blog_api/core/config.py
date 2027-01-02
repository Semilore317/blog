from enum import StrEnum
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LogLevel(StrEnum):
    """Supported application logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    """App Config loaded from env vars."""

    model_config = SettingsConfigDict(
        env_prefix="BLOG_API_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_name: str = "Abraham Bankole's Blog API"
    app_description: str = "Backend API for my personal blog."
    app_version: str = "0.1.0"
    environment: str = "development"

    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None

    github_client_id: str | None = None
    github_client_secret: SecretStr | None = None

    oauth_transaction_encryption_key: SecretStr | None = None
    oauth_redirect_base_url: str | None = None

    database_url: str = "sqlite:///./.data/blog.db"

    release_api_key: SecretStr | None = None

    log_level: LogLevel = LogLevel.INFO


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
