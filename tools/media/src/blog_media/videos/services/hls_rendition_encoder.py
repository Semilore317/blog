"""Encode individual fragmented MP4 HLS renditions."""

from collections.abc import Callable
from math import ceil
from pathlib import Path

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.models.video_rendition import VideoRendition
from blog_media.videos.services.ffmpeg_executor import FFmpegExecutor
from blog_media.videos.services.video_encoding_arguments import (
    VideoEncodingArguments,
)


class HLSRenditionEncoder:
    __slots__ = ("_executor",)

    def __init__(self, *, executor: FFmpegExecutor) -> None:
        self._executor = executor

    def encode(
        self,
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        rendition: VideoRendition,
        recipe: VideoRecipe,
        timeout_seconds: float,
        on_progress: Callable[[EncodingProgress], None] | None = None,
    ) -> None:
        if plan.delivery is not VideoDelivery.ADAPTIVE:
            raise ValueError("Expected an adaptive video processing plan")

        if rendition not in plan.renditions:
            raise ValueError("Rendition does not belong to processing plan")

        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError("Source must be a regular file")

        destination.mkdir(parents=True, exist_ok=False)
        destination = destination.resolve()

        arguments = self._build_arguments(
            source=source,
            destination=destination,
            plan=plan,
            rendition=rendition,
            recipe=recipe,
        )

        self._executor.execute(
            arguments,
            timeout_seconds=timeout_seconds,
            on_progress=on_progress,
        )

    @staticmethod
    def _build_arguments(
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        rendition: VideoRendition,
        recipe: VideoRecipe,
    ) -> tuple[str, ...]:
        bit_rate = rendition.target_bit_rate

        if bit_rate is None:
            raise ValueError("Adaptive rendition requires a target bitrate")

        max_bit_rate = bit_rate * 3 // 2
        buffer_size = max_bit_rate * 2

        segment_duration = recipe.segment_duration_seconds
        gop_size = ceil(rendition.frame_rate * segment_duration)

        return (
            *VideoEncodingArguments.common(
                source=source,
                plan=plan,
                rendition=rendition,
                recipe=recipe,
            ),
            # single threaded video encoding avoids non-deterministic
            # x264 rate-control behavior when VBV(Video Buffering Verifier) is enabled
            "-threads:v",
            str(recipe.HLS_VIDEO_THREADS),
            "-b:v",
            str(bit_rate),
            "-maxrate",
            str(max_bit_rate),
            "-bufsize",
            str(buffer_size),
            "-g",
            str(gop_size),
            "-sc_threshold",
            "0",
            "-flags",
            "+cgop",
            "-forced-idr",
            "1",
            "-force_key_frames",
            f"expr:gte(t,n_forced*{segment_duration})",
            "-f",
            "hls",
            "-hls_time",
            str(segment_duration),
            "-hls_playlist_type",
            "vod",
            "-hls_segment_type",
            "fmp4",
            "-hls_flags",
            "independent_segments",
            "-hls_fmp4_init_filename",
            "init.mp4",
            "-hls_segment_filename",
            str(destination / "segment-%06d.m4s"),
            "-start_number",
            "0",
            str(destination / "index.m3u8"),
        )
