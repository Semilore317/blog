"""Metadata describing generated image derivatives."""

from dataclasses import dataclass
from pathlib import Path

from blog_media.images.enums.image_format import ImageFormat
from blog_media.images.models.image_dimensions import ImageDimensions


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageDerivative:
    path: Path
    object_key: str
    format: ImageFormat
    dimensions: ImageDimensions
    size_bytes: int
    checksum: str

    def __post_init__(self) -> None:
        if self.size_bytes <= 0:
            raise ValueError("Derivative size must be positive")
