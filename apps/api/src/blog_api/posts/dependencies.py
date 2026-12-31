import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from blog_api.core.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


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
