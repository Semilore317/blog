"""Publication manifest for responsive images"""

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from blog_media.images.enums.image_format import ImageFormat
from blog_media.manifests.schemas.manifest_schema import (
    ManifestDimensions,
    ManifestSchema,
    MediaManifestBase,
    NonEmptyString,
    PositiveInteger,
    SHA256Digest,
)


class ImageVariant(ManifestSchema):
    path: NonEmptyString
    format: ImageFormat
    dimensions: ManifestDimensions
    size_bytes: PositiveInteger
    checksum: SHA256Digest


class ImageManifest(MediaManifestBase):
    type: Literal["image"] = "image"

    variants: Annotated[tuple[ImageVariant, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_variants(self) -> Self:
        paths: set[str] = set()
        sizes: set[tuple[ImageFormat, int]] = set()
        original_ratio = self.dimensions.width / self.dimensions.height

        for variant in self.variants:
            self.validate_asset_path(variant.path)

            if variant.path in paths:
                raise ValueError("Duplicate image variant path")

            paths.add(variant.path)

            size = (variant.format, variant.dimensions.width)

            if size in sizes:
                raise ValueError("Duplicate image variant format and width")

            sizes.add(size)

            if (
                variant.dimensions.width > self.dimensions.width
                or variant.dimensions.height > self.dimensions.height
            ):
                raise ValueError("Image variants must not upscale the original")

            variant_ratio = variant.dimensions.width / variant.dimensions.height

            relative_difference = abs(original_ratio - variant_ratio) / original_ratio

            if relative_difference > 0.01:
                raise ValueError("Image variant ratio is inconsistent")

            if not variant.path.endswith(f".{variant.format.extension}"):
                raise ValueError("Image variant extension does not match format")

        return self
