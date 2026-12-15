"""Inspect local media files using FFprobe."""

from pathlib import Path
from typing import Final

from blog_media.core.services.process_runner import ProcessRunner
from blog_media.videos.models.media_probe_result import MediaProbeResult
from blog_media.videos.models.video_toolchain import VideoToolchain
from blog_media.videos.parsers.media_probe_parser import MediaProbeParser


class VideoInspector:
    __slots__ = "_toolchain"

    PROBE_TIMEOUT_SECONDS: Final[float] = 30.0

    def __init__(self, *, toolchain: VideoToolchain) -> None:
        self._toolchain = toolchain

    def inspect(self, source: Path) -> MediaProbeResult:
        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError(f"Source is not a regular file: {source}")

        execution = ProcessRunner.run(
            (
                str(self._toolchain.ffprobe.path),
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                str(source),
            ),
            timeout_seconds=self.PROBE_TIMEOUT_SECONDS,
        )

        return MediaProbeParser.parse(
            execution.stdout,
            source=source,
        )
