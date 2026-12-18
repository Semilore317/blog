"""Common FFmpeg arguments for publication video encoding."""

from pathlib import Path

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.models.video_rendition import VideoRendition


class VideoEncodingArguments:
    @staticmethod
    def common(
        *,
        source: Path,
        plan: VideoProcessingPlan,
        rendition: VideoRendition,
        recipe: VideoRecipe,
    ) -> tuple[str, ...]:
        width, height = rendition.dimensions.as_tuple()

        rate = rendition.frame_rate
        frame_rate = f"{rate.numerator}/{rate.denominator}"

        video_filter = (
            f"scale={width}:{height}:flags=lanczos,"
            f"setsar=1,"
            f"fps={frame_rate}"
        )  # fmt: skip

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
            *VideoEncodingArguments._audio(plan=plan, recipe=recipe),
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
            "-pix_fmt",
            recipe.PIXEL_FORMAT,
            "-fps_mode",
            "cfr",
        )

    @staticmethod
    def _audio(
        *,
        plan: VideoProcessingPlan,
        recipe: VideoRecipe,
    ) -> tuple[str, ...]:
        if plan.audio_stream_index is None:
            return ("-an",)

        return (
            "-map",
            f"0:{plan.audio_stream_index}",
            "-c:a",
            recipe.AUDIO_ENCODER,
            "-b:a",
            str(recipe.audio_bit_rate),
            "-ar",
            str(recipe.audio_sample_rate),
        )
