"""Union of supported publication manifest types."""

from typing import Annotated

from pydantic import Field

from blog_media.manifests.schemas.image_manifest import ImageManifest
from blog_media.manifests.schemas.video_manifest import VideoManifest

type MediaManifest = Annotated[
    ImageManifest | VideoManifest,
    Field(discriminator="type"),
]
