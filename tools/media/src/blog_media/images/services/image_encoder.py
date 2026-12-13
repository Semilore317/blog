"""Encode normalized raster images into delivery formats."""

from pathlib import Path

from PIL import Image

from blog_media.images.config.image_recipe import ImageRecipe
from blog_media.images.enums.image_format import ImageFormat

type EncoderOptions = dict[str, int | bool]


class ImageEncoder:
    @staticmethod
    def options_for(
        format_: ImageFormat,
        recipe: ImageRecipe,
    ) -> EncoderOptions:
        match format_:
            case ImageFormat.AVIF:
                return {
                    "quality": recipe.avif_quality,
                    "speed": ImageRecipe.AVIF_SPEED,
                }

            case ImageFormat.WEBP:
                return {
                    "quality": recipe.webp_quality,
                    "method": ImageRecipe.WEBP_METHOD,
                }

            case ImageFormat.JPEG:
                return {
                    "quality": recipe.jpeg_quality,
                    "subsampling": ImageRecipe.JPEG_SUBSAMPLING,
                    "optimize": ImageRecipe.JPEG_OPTIMIZE,
                    "progressive": ImageRecipe.JPEG_PROGRESSIVE,
                }

            case ImageFormat.PNG:
                return {
                    "compress_level": ImageRecipe.PNG_COMPRESS_LEVEL,
                }

    @staticmethod
    def encode(
        image: Image.Image,
        destination: Path,
        format_: ImageFormat,
        recipe: ImageRecipe,
    ) -> None:
        if image.mode not in ("RGB", "RGBA"):
            raise ValueError("Image must be normalized before encoding")

        if image.mode == "RGBA" and not format_.supports_alpha:
            raise ValueError(f"{format_.value} does not support transparency")

        if image.info:
            raise ValueError("Image metadata must be sanitized before encoding")

        if destination.suffix.lower() != f".{format_.value}":
            raise ValueError("Destination extension does not match output format")

        options = ImageEncoder.options_for(
            format_,
            recipe,
        )

        image.save(
            destination,
            format=format_.pillow_format,
            **options,  # equivalent to quality=85, optimize=True
        )
