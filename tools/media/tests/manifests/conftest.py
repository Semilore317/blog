import hashlib
from uuid import uuid4

import pytest

from blog_media.images.enums.image_format import ImageFormat
from blog_media.manifests.schemas.image_manifest import ImageManifest, ImageVariant
from blog_media.manifests.schemas.manifest_schema import ManifestDimensions
from blog_media.manifests.schemas.video_manifest import ProgressiveVideoVariant, VideoManifest


@pytest.fixture
def asset_content() -> bytes:
    return b"generated image asset"


@pytest.fixture
def image_manifest(asset_content: bytes) -> ImageManifest:
    media_id = uuid4()
    version = "a" * 64

    variant = ImageVariant(
        path=f"media/{media_id}/{version}/480.webp",
        format=ImageFormat.WEBP,
        dimensions=ManifestDimensions(
            width=480,
            height=270,
        ),
        size_bytes=len(asset_content),
        checksum=hashlib.sha256(asset_content).hexdigest(),
    )

    return ImageManifest.model_validate(
        {
            "id": media_id,
            "asset_version": version,
            "source": "Test image",
            "alternative_text": "Image used for testing",
            "rights": "All rights reserved",
            "dimensions": ManifestDimensions(
                width=1920,
                height=1080,
            ),
            "variants": (variant,),
        }
    )


@pytest.fixture
def video_manifest(
    image_manifest: ImageManifest,
    asset_content: bytes,
) -> VideoManifest:
    prefix = f"media/{image_manifest.id}/{image_manifest.asset_version}"

    variant = ProgressiveVideoVariant(
        path=f"{prefix}/video.mp4",
        size_bytes=len(asset_content),
        checksum=hashlib.sha256(asset_content).hexdigest(),
        dimensions=image_manifest.dimensions,
    )

    return VideoManifest.model_validate(
        {
            **image_manifest.model_dump(exclude={"type", "variants"}),
            "type": "video",
            "duration_seconds": 10.0,
            "contains_speech": False,
            "poster": image_manifest.variants[0],
            "variants": (variant,),
        }
    )
