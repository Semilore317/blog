from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from blog_api.database.dependencies import get_db_session
from blog_api.posts.dependencies import require_release_api_key
from blog_api.posts.release_service import ManifestReleaseService
from blog_api.posts.schemas import (
    ManifestReleaseResponse,
    PostManifestRequest,
)

router = APIRouter(
    prefix="/posts",
    tags=["Posts"],
)


@router.post("/releases", response_model=ManifestReleaseResponse)
def apply_manifest_release(
    manifest: PostManifestRequest,
    session: Annotated[Session, Depends(get_db_session)],
    _: Annotated[None, Depends(require_release_api_key)],
) -> ManifestReleaseResponse:
    release = ManifestReleaseService(session).apply(manifest)

    return ManifestReleaseResponse(
        releaseNumber=release.release_number,
        manifestVersion=release.manifest_version,
    )
