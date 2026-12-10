"""Inspection of source raster images."""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image


@dataclass(frozen=True, slots=True)  # slots declares a fixed set of instance attributes
class ImageInfo:
    format: str
    mode: str
    width: int
    height: int
    frame_count: int
    size_bytes: int

    @property
    def pixel_count(self) -> int:
        return self.width * self.height

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


class ImageInspector:
    @staticmethod
    def inspect(source: Path) -> ImageInfo:
        with Image.open(source) as image:
            image_format = image.format

            if image_format is None:
                raise ValueError("Unable to identify image format")

            return ImageInfo(
                format=image_format,
                mode=image.mode,
                width=image.width,
                height=image.height,
                frame_count=getattr(image, "n_frames", 1),
                size_bytes=source.stat().st_size,
            )
