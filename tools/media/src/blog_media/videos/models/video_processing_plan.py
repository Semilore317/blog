"""Complete plan for a video processing operation."""

from dataclasses import dataclass
from decimal import Decimal

from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.video_rendition import VideoRendition


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoProcessingPlan:
    delivery: VideoDelivery
    duration_seconds: Decimal

    video_stream_index: int
    audio_stream_index: int | None

    renditions: tuple[VideoRendition, ...]

    def __post_init__(self) -> None:
        if not self.duration_seconds.is_finite() or self.duration_seconds <= 0:
            raise ValueError("Invalid video duration")

        if self.video_stream_index < 0:
            raise ValueError("Invalid video stream index")

        if self.audio_stream_index is not None and (
            self.audio_stream_index < 0 or self.audio_stream_index == self.video_stream_index
        ):
            raise ValueError("Invalid audio stream index")

        if not self.renditions:
            raise ValueError("At least one rendition is required")

        names = tuple(rendition.name for rendition in self.renditions)

        if len(names) != len(set(names)):
            raise ValueError("Duplicate rendition names")

        if self.delivery is VideoDelivery.PROGRESSIVE:
            if len(self.renditions) != 1:
                raise ValueError("Progressive delivery requires one rendition")

            if self.renditions[0].target_bit_rate is not None:
                raise ValueError("Progressive delivery uses CRF")
        elif any(rendition.target_bit_rate is None for rendition in self.renditions):
            raise ValueError("Adaptive renditions require bitrate targets")
