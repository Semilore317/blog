"""Audio-specific stream information"""

from dataclasses import dataclass

from blog_media.videos.models.stream_info import StreamInfo


@dataclass(frozen=True, slots=True, kw_only=True)
class AudioStreamInfo(StreamInfo):
    sample_rate: int | None
    channels: int | None
    channel_layout: str | None

    def __post_init__(self) -> None:
        StreamInfo.__post_init__(self)

        if self.sample_rate is not None and self.sample_rate <= 0:
            raise ValueError("Sample rate must be positive")

        if self.channels is not None and self.channels <= 0:
            raise ValueError("Channel count must be positive")
