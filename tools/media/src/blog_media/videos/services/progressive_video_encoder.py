"""Encode progress, browser-compatible MP4 video"""

from collections.abc import Callable
from pathlib import Path

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.services.ffmpeg_executor import FFmpegExecutor
from blog_media.videos.services.video_encoding_arguments import VideoEncodingArguments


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
        return (
            *VideoEncodingArguments.common(
                source=source,
                plan=plan,
                rendition=plan.renditions[0],
                recipe=recipe,
            ),
            "-crf",
            str(recipe.crf),
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(destination),
        )
