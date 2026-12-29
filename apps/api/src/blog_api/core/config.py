from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App Config loaded from env vars."""

    model_config = SettingsConfigDict(
        env_prefix="BLOG_API_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Abraham Bankole's Blog API"
    app_description: str = "Backend API for my personal blog."
    app_version: str = "0.1.0"
    environment: str = "development"


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
