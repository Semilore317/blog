"""Metadata describing a source raster image."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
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
