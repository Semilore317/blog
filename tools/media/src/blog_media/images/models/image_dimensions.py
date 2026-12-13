"""Image dimensions and responsive size planning"""

from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class ImageDimensions:
    width: int
    height: int

    def __post_init__(self) -> None:
        if (
            type(self.width) is not int
            or type(self.height) is not int
            or self.width <= 0
            or self.height <= 0
        ):
            raise ValueError("Image dimensions must be positive integers")

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height

    @property
    def pixel_count(self) -> int:
        return self.width * self.height

    def as_tuple(self) -> tuple[int, int]:
        return self.width, self.height

    def scaled_to_width(self, width: int) -> Self:
        if type(width) is not int or width <= 0:
            raise ValueError("Target width must be a positive integer")

        if width > self.width:
            raise ValueError("Image upscaling is not permitted")

        # avoiding doing round(self.height * width / self.width)
        # because round has ties-to-even rounding
        height = max(
            1,
            (self.height * width + self.width // 2) // self.width,
        )

        return type(self)(
            width=width,
            height=height,
        )
