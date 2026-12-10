"""Supported image output formats."""

from enum import StrEnum


class ImageFormat(StrEnum):
    AVIF = "avif"
    WEBP = "webp"
    JPEG = "jpeg"
    PNG = "png"

    @property
    def extension(self) -> str:
        return self.value

    @property
    def pillow_format(self) -> str:
        return self.value.upper()

    @property
    def supports_alpha(self) -> bool:
        return self is not ImageFormat.JPEG
