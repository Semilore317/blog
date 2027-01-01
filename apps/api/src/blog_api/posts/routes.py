from typing import Annotated

from fastapi import APIRouter, Depends

from blog_api.posts.application.release_service import ManifestReleaseService
from blog_api.posts.dependencies import (
    get_manifest_release_service,
    require_release_api_key,
)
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
    service: Annotated[ManifestReleaseService, Depends(get_manifest_release_service)],
    _: Annotated[None, Depends(require_release_api_key)],
) -> ManifestReleaseResponse:
    release = service.apply(manifest)

    return ManifestReleaseResponse(
        releaseNumber=release.release_number,
        manifestVersion=release.manifest_version,
    )
