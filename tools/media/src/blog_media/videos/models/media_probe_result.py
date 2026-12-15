"""Structured result of a media probing operation."""

from dataclasses import dataclass
from pathlib import Path

from blog_media.videos.models.audio_stream_info import AudioStreamInfo
from blog_media.videos.models.container_info import ContainerInfo
from blog_media.videos.models.video_stream_info import VideoStreamInfo


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaProbeResult:
    source: Path
    container: ContainerInfo
    video_streams: tuple[VideoStreamInfo, ...]
    audio_streams: tuple[AudioStreamInfo, ...]
    other_stream_count: int

    def __post_init__(self) -> None:
        if self.other_stream_count < 0:
            raise ValueError("Stream count cannot be negative")

        indices = [stream.index for stream in (*self.video_streams, *self.audio_streams)]
        if len(indices) != len(set(indices)):
            raise ValueError("Duplicate stream indices.")

    @property
    def stream_count(self) -> int:
        return len(self.video_streams) + len(self.audio_streams) + self.other_stream_count

    @property
    def has_video(self) -> bool:
        return any(not stream.is_attached_picture for stream in self.video_streams)

    @property
    def has_audio(self) -> bool:
        return bool(self.audio_streams)

    @property
    def primary_video(self) -> VideoStreamInfo | None:
        candidates = tuple(
            stream for stream in self.video_streams if not stream.is_attached_picture
        )

        return next(
            (stream for stream in candidates if stream.is_default),
            candidates[0] if candidates else None,
        )

    @property
    def primary_audio(self) -> AudioStreamInfo | None:
        return next(
            (stream for stream in self.audio_streams if stream.is_default),
            self.audio_streams[0] if self.audio_streams else None,
        )
