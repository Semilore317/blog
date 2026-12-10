"""Config for responsive image processing."""

from dataclasses import dataclass

from blog_media.hashing import ProcessingRecipe
from blog_media.images.formats import ImageFormat


@dataclass(frozen=True, slots=True)
class ImageRecipe:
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
