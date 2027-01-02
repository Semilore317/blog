from authlib.integrations.starlette_client import OAuth
from pydantic import SecretStr

from blog_api.core.config import Settings


def create_oauth_registry(settings: Settings) -> OAuth:
    """Create the OAuth registry from application settings."""

    def _get_provider_credentials(
        provider: str,
        client_id: str | None,
        client_secret: SecretStr | None,
    ) -> tuple[str, str] | None:
        """Return a provider's credentials, rejecting incomplete"""
        if client_id is None and client_secret is None:
            return None

        if client_id is None or client_secret is None:
            raise ValueError(f"Both client ID and client secret must be configured for {provider}.")

        return client_id, client_secret.get_secret_value()

    oauth = OAuth()

    google_credentials = _get_provider_credentials(
        "Google",
        settings.google_client_id,
        settings.google_client_secret,
    )

    if google_credentials is not None:
        google_client_id, google_client_secret = google_credentials

        oauth.register(
            name="google",
            client_id=google_client_id,
            client_secret=google_client_secret,
            server_metadata_url=("https://accounts.google.com/.well-known/openid-configuration"),
            client_kwargs={
                "scope": "openid email profile",
                "code_challenge_method": "S256",
            },
        )

    github_credentials = _get_provider_credentials(
        "GitHub",
        settings.github_client_id,
        settings.github_client_secret,
    )

    if github_credentials is not None:
        github_client_id, github_client_secret = github_credentials

        oauth.register(
            name="github",
            client_id=github_client_id,
            client_secret=github_client_secret,
            authorize_url="https://github.com/login/oauth/authorize",
            access_token_url="https://github.com/logini/oauth/access_token",
            api_base_url="https://api.github.com/",
            client_kwargs={
                "scope": "read:user user:email",
                "code_challenge_method": "S256",
            },
        )
    return oauth
