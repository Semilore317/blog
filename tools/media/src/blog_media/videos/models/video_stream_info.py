"""Video-specific stream information."""

from dataclasses import dataclass
from fractions import Fraction

from blog_media.videos.models.stream_info import StreamInfo


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoStreamInfo(StreamInfo):
    width: int
    height: int
    pixel_format: str | None
    average_frame_rate: Fraction | None
    base_frame_rate: Fraction | None
    sample_aspect_ratio: Fraction | None
    frame_count: int | None
    rotation_degrees: int
    is_attached_picture: bool

    def __post_init__(self) -> None:
        StreamInfo.__post_init__(self)

        if self.width <= 0 or self.height <= 0:
            raise ValueError("Video dimensions must be positive")

        for rate in (
            self.average_frame_rate,
            self.base_frame_rate,
            self.sample_aspect_ratio,
        ):
            if rate is not None and rate <= 0:
                raise ValueError("Video ratios must be positive")

    @property
    def display_aspect_ratio(self) -> Fraction | None:
        if self.sample_aspect_ratio is None:
            return None

        ratio = Fraction(self.width, self.height) * self.sample_aspect_ratio

        if self.rotation_degrees % 360 in (90, 270):
            return 1 / ratio

        if self.rotation_degrees % 360 == 0:
            return ratio

        return None
