import secrets
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager
from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from blog_api.core.config import get_settings
from blog_api.posts.application.release_service import ManifestReleaseService

bearer_scheme = HTTPBearer(auto_error=False)


def get_manifest_release_service(request: Request) -> Generator[ManifestReleaseService]:
    provider = cast(
        Callable[[], AbstractContextManager[ManifestReleaseService]],
        request.app.state.manifest_release_service_provider,
    )

    with provider() as service:
        yield service


def require_release_api_key(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> None:
    settings = get_settings()

    if settings.release_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Release endpoint is not configured.",
        )

    if credentials is None or not secrets.compare_digest(
        credentials.credentials,
        settings.release_api_key.get_secret_value(),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing release credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )
