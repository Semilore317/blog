"""Extract and encode a publication video poster."""

from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from blog_media.images.config.image_recipe import ImageRecipe
from blog_media.images.enums.image_format import ImageFormat
from blog_media.images.models.image_dimensions import ImageDimensions
from blog_media.images.services.image_encoder import ImageEncoder
from blog_media.images.services.image_normalizer import ImageNormalizer
from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.services.ffmpeg_executor import FFmpegExecutor


class VideoPosterGenerator:
    __slots__ = ("_executor",)

    def __init__(self, *, executor: FFmpegExecutor) -> None:
        self._executor = executor

    def generate(
        self,
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        recipe: VideoRecipe,
        timeout_seconds: float,
    ) -> ImageDimensions:
        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError("Source must be a regular file")

        if destination.suffix.lower() != ".webp":
            raise ValueError("Poster destination must be a WebP file")

        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)

        timestamp = Decimal(recipe.poster_timestamp_ms) / 1000

        if timestamp >= plan.duration_seconds:
            raise ValueError("Poster timestamp exceeds video duration")

        dimensions = self._dimensions(
            plan=plan,
            recipe=recipe,
        )

        with TemporaryDirectory(
            prefix=".poster-",
            dir=destination.parent,
        ) as directory:
            frame = Path(directory) / "frame.png"

            self._extract_frame(
                source=source,
                destination=frame,
                stream_index=plan.video_stream_index,
                timestamp=timestamp,
                dimensions=dimensions,
                timeout_seconds=timeout_seconds,
            )

            normalized = ImageNormalizer.normalize(frame)

            try:
                if normalized.size != (
                    dimensions.width,
                    dimensions.height,
                ):
                    raise RuntimeError("Unexpected poster dimensions")

                ImageEncoder.encode(
                    image=normalized,
                    destination=destination,
                    format_=ImageFormat.WEBP,
                    recipe=ImageRecipe(
                        formats=(ImageFormat.WEBP,),
                        webp_quality=recipe.POSTER_WEBP_QUALITY,
                    ),
                )
            finally:
                normalized.close()

        return dimensions

    @staticmethod
    def _dimensions(
        *,
        plan: VideoProcessingPlan,
        recipe: VideoRecipe,
    ) -> ImageDimensions:
        largest = max(
            plan.renditions,
            key=lambda rendition: rendition.dimensions.pixel_count,
        ).dimensions

        scale = min(
            Fraction(1),
            Fraction(recipe.POSTER_MAX_LONG_EDGE, largest.long_edge),
        )

        return ImageDimensions(
            width=max(1, int(largest.width * scale)),
            height=max(1, int(largest.height * scale)),
        )

    def _extract_frame(
        self,
        *,
        source: Path,
        destination: Path,
        stream_index: int,
        timestamp: Decimal,
        dimensions: ImageDimensions,
        timeout_seconds: float,
    ) -> None:
        video_filter = ",".join(
            (
                f"scale={dimensions.width}:{dimensions.height}:flags=lanczos",
                "setsar=1",
                "format=rgb24",
            )
        )

        self._executor.execute(
            (
                "-n",
                "-xerror",
                "-protocol_whitelist",
                "file",
                "-ss",
                format(timestamp, "f"),
                "-autorotate",
                "-i",
                str(source),
                "-map",
                f"0:{stream_index}",
                "-an",
                "-map_metadata",
                "-1",
                "-map_metadata:s",
                "-1",
                "-vf",
                video_filter,
                "-frames:v",
                "1",
                "-c:v",
                "png",
                "-threads:v",
                "1",
                "-f",
                "image2",
                str(destination),
            ),
            timeout_seconds=timeout_seconds,
        )

        if not destination.is_file():
            raise RuntimeError("FFmpeg did not extract a poster frame")
