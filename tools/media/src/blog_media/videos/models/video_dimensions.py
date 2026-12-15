"""Dimensions compatible with the publication video encoder."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoDimensions:
    width: int
    height: int

    def __post_init__(self) -> None:
        for dimensions in (self.width, self.height):
            if type(dimensions) is not int or dimensions <= 0 or dimensions % 2 != 0:
                raise ValueError("Video dimensions must be positive even integers")

    @property
    def long_edge(self) -> int:
        return max(self.width, self.height)

    @property
    def short_edge(self) -> int:
        return min(self.width, self.height)

    @property
    def pixel_count(self) -> int:
        return self.width * self.height

    def as_tuple(self) -> tuple[int, int]:
        return self.width, self.height
