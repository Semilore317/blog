"""Result of a complete image processing operation"""

from dataclasses import dataclass

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.images.models.image_derivative import ImageDerivative
from blog_media.images.models.image_dimensions import ImageDimensions


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageProcessingResult:
    identity: AssetIdentity
    source_dimensions: ImageDimensions
    derivatives: tuple[ImageDerivative, ...]

    def __post_init__(self) -> None:
        if not self.derivatives:
            raise ValueError("Processing must produce at least on derivative")

    @property
    def total_size_bytes(self) -> int:
        return sum(derivative.size_bytes for derivative in self.derivatives)
