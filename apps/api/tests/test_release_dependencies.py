import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr

from blog_api.core.config import Settings
from blog_api.posts.dependencies import require_release_api_key


def make_settings(api_key: str | None) -> Settings:
    return Settings(
        release_api_key=SecretStr(api_key) if api_key else None,
    )


# server key not configured raises 503
def test_release_authentication_fails_when_key_is_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: make_settings(None),
    )

    with pytest.raises(HTTPException) as exc_info:
        require_release_api_key(None)

    assert exc_info.value.status_code == 503


# no creds supplied raise 401
def test_release_authentication_fails_when_credentials_are_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: make_settings("test_secret"),
    )

    with pytest.raises(HTTPException) as exc_info:
        require_release_api_key(None)

    assert exc_info.value.status_code == 401
    assert exc_info.value.headers == {"WWW-Authenticate": "Bearer"}


# wrong token supplied raises 401
def test_release_authentication_rejects_invalid_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: make_settings("correct-secret"),
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="wrong-secret",
    )

    with pytest.raises(HTTPException) as exc_info:
        require_release_api_key(credentials)

    assert exc_info.value.status_code == 401


# correct token supplied returns None(access granted)
def test_release_authentication_accepts_valid_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: make_settings("correct-secret"),
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="correct-secret",
    )

    result = require_release_api_key(credentials)

    assert result is None
