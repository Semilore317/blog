import pytest
from authlib.integrations.starlette_client import OAuth
from pydantic import SecretStr

from blog_api.auth.oauth import create_oauth_registry
from blog_api.core.config import Settings


def test_oauth_registry_registers_google() -> None:
    settings = Settings(
        google_client_id="google-id",
        google_client_secret=SecretStr("google-secret"),
    )

    oauth = create_oauth_registry(settings)

    assert isinstance(oauth, OAuth)

    client = oauth.create_client("google")
    assert client is not None
    assert client.client_id == "google-id"
    assert client.client_secret == "google-secret"
    assert client.client_kwargs["code_challenge_method"] == "S256"


def test_oauth_registry_registers_github() -> None:
    settings = Settings(
        github_client_id="github-id",
        github_client_secret=SecretStr("github-secret"),
    )

    oauth = create_oauth_registry(settings)

    client = oauth.create_client("github")
    assert client is not None
    assert client.client_id == "github-id"
    assert client.client_secret == "github-secret"
    assert client.client_kwargs["code_challenge_method"] == "S256"


def test_oauth_registry_supports_both_providers() -> None:
    settings = Settings(
        google_client_id="google-id",
        google_client_secret=SecretStr("google-secret"),
        github_client_id="github-id",
        github_client_secret=SecretStr("github-secret"),
    )

    oauth = create_oauth_registry(settings)

    assert oauth.create_client("google") is not None
    assert oauth.create_client("github") is not None


def test_oauth_registry_allows_no_configured_providers() -> None:
    oauth = create_oauth_registry(Settings())

    assert isinstance(oauth, OAuth)
    assert oauth.create_client("google") is None
    assert oauth.create_client("github") is None


@pytest.mark.parametrize(
    ("client_id", "client_secret"),
    [
        ("google-id", None),
        (None, SecretStr("google-secret")),
    ],
)
def test_oauth_registry_rejects_incomplete_google_credentials(
    client_id: str | None,
    client_secret: SecretStr | None,
) -> None:
    settings = Settings(
        google_client_id=client_id,
        google_client_secret=client_secret,
    )

    with pytest.raises(ValueError, match="Google"):
        create_oauth_registry(settings)
