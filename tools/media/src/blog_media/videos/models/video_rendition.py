"""A planned video delivery rendition."""

from dataclasses import dataclass
from fractions import Fraction

from blog_media.videos.models.video_dimensions import VideoDimensions


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoRendition:
    dimensions: VideoDimensions
    frame_rate: Fraction
    target_bit_rate: int | None

    def __post_init__(self) -> None:
        if self.frame_rate <= 0:
            raise ValueError("Frame rate must be positive")

        if self.target_bit_rate is not None and self.target_bit_rate <= 0:
            raise ValueError("Target bitrate must be positive")

    @property
    def name(self) -> str:
        return f"{self.dimensions.short_edge}"
