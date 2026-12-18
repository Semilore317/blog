"""Encode progress, browser-compatible MP4 video"""

from collections.abc import Callable
from pathlib import Path

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.services.ffmpeg_executor import FFmpegExecutor


class ProgressiveVideoEncoder:
    __slots__ = "_executor"

    def __init__(self, *, executor: FFmpegExecutor) -> None:
        self._executor = executor

    def encode(
        self,
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        recipe: VideoRecipe,
        timeout_seconds: float,
        on_progress: Callable[[EncodingProgress], None] | None = None,
    ) -> None:
        if plan.delivery is not VideoDelivery.PROGRESSIVE:
            raise ValueError("Expected a progressive video processing plan")

        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError("Source must be a regular file")

        if destination.suffix.lower() != ".mp4":
            raise ValueError("Progressive video destination must be an MP4 file")

        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)

        destination = destination.resolve()

        arguments = self._build_arguments(
            source=source, destination=destination, plan=plan, recipe=recipe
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
        recipe: VideoRecipe,
    ) -> tuple[str, ...]:
        rendition = plan.renditions[0]

        width, height = rendition.dimensions.as_tuple()

        rate = rendition.frame_rate
        frame_rate = f"{rate.numerator}/{rate.denominator}"

        video_filter = f"scale={width}:{height}:flags=lanczos,setsar=1,fps={frame_rate}"

        audio_arguments: tuple[str, ...]

        if plan.audio_stream_index is None:
            audio_arguments = ("-an",)
        else:
            audio_arguments = (
                "-map",
                f"0:{plan.audio_stream_index}",
                "-c:a",
                recipe.AUDIO_ENCODER,
                "-b:a",
                str(recipe.audio_bit_rate),
                "-ar",
                str(recipe.audio_sample_rate),
            )

        return (
            "-n",
            "-xerror",
            "-protocol_whitelist",
            "file",
            "-autorotate",
            "-i",
            str(source),
            "-map",
            f"0:{plan.video_stream_index}",
            *audio_arguments,
            "-map_metadata",
            "-1",
            "-map_metadata:s",
            "-1",
            "-map_chapters",
            "-1",
            "-vf",
            video_filter,
            "-c:v",
            recipe.VIDEO_ENCODER,
            "-preset",
            recipe.preset.value,
            "-crf",
            str(recipe.crf),
            "-pix_fmt",
            recipe.PIXEL_FORMAT,
            "-fps_mode",
            "cfr",
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(destination),
        )
