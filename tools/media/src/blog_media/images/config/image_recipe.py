"""Config for responsive image processing."""

from dataclasses import dataclass
from typing import ClassVar

from blog_media.core.services.asset_hasher import ProcessingRecipe
from blog_media.images.enums.image_format import ImageFormat


@dataclass(frozen=True, slots=True)
class ImageRecipe:
    AVIF_SPEED: ClassVar[int] = 6
    WEBP_METHOD: ClassVar[int] = 4
    JPEG_SUBSAMPLING: ClassVar[int] = 0
    JPEG_OPTIMIZE: ClassVar[bool] = True
    JPEG_PROGRESSIVE: ClassVar[bool] = True
    PNG_COMPRESS_LEVEL: ClassVar[int] = 6

    widths: tuple[int, ...] = (
        480,
        768,
        1200,
        1600,
        2400,
    )

    formats: tuple[ImageFormat, ...] = (
        ImageFormat.AVIF,
        ImageFormat.WEBP,
        ImageFormat.JPEG,
    )

    avif_quality: int = 60
    webp_quality: int = 82
    jpeg_quality: int = 85

    def __post_init__(self) -> None:
        self._validate_widths()
        self._validate_formats()
        self._validate_quality()

    def to_processing_recipe(self) -> ProcessingRecipe:
        return {
            "kind": "image",
            "recipe_revision": 1,
            "widths": list(self.widths),
            "formats": [format_.value for format_ in self.formats],
            "avif_quality": self.avif_quality,
            "webp_quality": self.webp_quality,
            "jpeg_quality": self.jpeg_quality,
            "allow_upscaling": False,
            "apply_exif_orientation": True,  # exchangeable image file format
            "strip_metadata": True,
            "resampling": "lanczos",
            "avif_speed": self.AVIF_SPEED,
            "webp_method": self.WEBP_METHOD,
            "jpeg_subsampling": self.JPEG_SUBSAMPLING,
            "jpeg_optimize": self.JPEG_OPTIMIZE,
            "jpeg_progressive": self.JPEG_PROGRESSIVE,
            "png_compress_level": self.PNG_COMPRESS_LEVEL,
            "transparent_fallback": "png",
            "dimensions_rounding": "half_up",
        }

    def _validate_widths(self) -> None:
        if not self.widths:
            raise ValueError("At least one width is required")

        if any(type(width) is not int or width <= 0 for width in self.widths):
            raise ValueError("Widths must be positive integers")

        if tuple(sorted(set(self.widths))) != self.widths:
            raise ValueError("Widths must be unique and sorted in ascending order")

    def _validate_formats(self) -> None:
        if not self.formats:
            raise ValueError("At least one output format is required")

        if len(set(self.formats)) != len(self.formats):
            raise ValueError("Output formats must be unique")

    def _validate_quality(self) -> None:
        qualities = (
            self.avif_quality,
            self.webp_quality,
            self.jpeg_quality,
        )

        if any(type(quality) is not int or not 1 <= quality <= 100 for quality in qualities):
            raise ValueError("Compression quality must be an integer between 1 and 100")
