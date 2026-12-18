"""Execute FFmpeg commands with structured progress reporting."""

from collections.abc import Callable

from blog_media.core.services.streaming_process_runner import StreamingProcessRunner
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.video_toolchain import VideoToolchain
from blog_media.videos.parsers.ffmpeg_progress_parser import FFmpegProgressParser


class FFmpegExecutor:
    __slots__ = "_toolchain"

    def __init__(self, *, toolchain: VideoToolchain) -> None:
        self._toolchain = toolchain

    def execute(
        self,
        arguments: tuple[str, ...],
        *,
        timeout_seconds: float,
        on_progress: Callable[[EncodingProgress], None] | None = None,
    ) -> None:
        parser = FFmpegProgressParser()

        # use a closure to capture the execution-local parser and progress callback
        # adapts raw stdout bytes into structured encoding progress events.
        def consume_stdout(chunk: bytes) -> None:
            for progress in parser.feed(chunk):
                if on_progress is not None:
                    on_progress(progress)

        command = (
            str(self._toolchain.ffmpeg.path),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-nostats",
            "-stats_period",
            "0.5",
            "-progress",
            "pipe:1",
            *arguments,  # * spreads/unpacks
        )

        StreamingProcessRunner.run(
            command,
            timeout_seconds=timeout_seconds,
            on_stdout=consume_stdout,
        )

        parser.finish()
