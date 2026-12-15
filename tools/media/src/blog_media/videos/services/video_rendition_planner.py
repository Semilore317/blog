"""Plan responsive video renditions without performing encoding."""

from decimal import Decimal
from fractions import Fraction
from typing import ClassVar

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.media_probe_result import MediaProbeResult
from blog_media.videos.models.video_dimensions import VideoDimensions
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.models.video_rendition import VideoRendition
from blog_media.videos.models.video_stream_info import VideoStreamInfo


class VideoRenditionPlanner:
    REFERENCE_BIT_RATES: ClassVar[tuple[tuple[int, int], ...]] = (
        (360, 600_000),
        (480, 1_200_000),
        (720, 2_500_000),
        (1080, 4_500_000),
    )

    @classmethod
    def plan(
        cls,
        *,
        probe: MediaProbeResult,
        recipe: VideoRecipe,
    ) -> VideoProcessingPlan:
        video = probe.primary_video
        audio = probe.primary_audio

        if video is None:
            raise ValueError("Source contains no playable video stream")

        duration: Decimal | None = probe.container.duration_seconds

        if duration is None:
            duration = video.duration_seconds

        if duration is None:
            raise ValueError("Unable to determine video duration")

        delivery = recipe.delivery_for(duration)

        width, height = cls._display_dimensions(video)
        frame_rate = cls._frame_rate(video, recipe)

        maximum = cls._fit_dimensions(
            width=width,
            height=height,
            max_long_edge=recipe.max_long_edge,
            max_short_edge=recipe.max_short_edge,
        )
        renditions: list[VideoRendition] = []

        if delivery is VideoDelivery.PROGRESSIVE:
            renditions.append(
                VideoRendition(
                    dimensions=maximum,
                    frame_rate=frame_rate,
                    target_bit_rate=None,
                )
            )
        else:
            edges = sorted({min(edge, maximum.short_edge) for edge in recipe.rendition_short_edges})

            for edge in edges:
                dimensions = cls._fit_dimensions(
                    width=width,
                    height=height,
                    max_long_edge=maximum.long_edge,
                    max_short_edge=edge,
                )

                renditions.append(
                    VideoRendition(
                        dimensions=dimensions,
                        frame_rate=frame_rate,
                        target_bit_rate=cls._taget_bit_rate(
                            dimensions=dimensions,
                            frame_rate=frame_rate,
                        ),
                    )
                )
        return VideoProcessingPlan(
            delivery=delivery,
            duration_seconds=duration,
            video_stream_index=video.index,
            audio_stream_index=(audio.index if audio is not None else None),
            renditions=tuple(renditions),
        )

    @staticmethod
    def _display_dimensions(
        stream: VideoStreamInfo,
    ) -> tuple[Fraction, Fraction]:
        width = Fraction(stream.width)
        height = Fraction(stream.height)

        sar = stream.sample_aspect_ratio if stream.sample_aspect_ratio is not None else Fraction(1)

        if sar > 1:
            height /= sar
        elif sar < 1:
            width *= sar

        rotation = stream.rotation_degrees % 360

        match rotation:
            case 0 | 180:
                return width, height

            case 90 | 270:
                return height, width

            case _:
                raise ValueError(f"Unsupported rotation: {rotation} degrees")

    @staticmethod
    def _fit_dimensions(
        *,
        width: Fraction,
        height: Fraction,
        max_long_edge: int,
        max_short_edge: int,
    ) -> VideoDimensions:
        long_edge = max(width, height)
        short_edge = min(width, height)

        scale = min(
            Fraction(1),
            Fraction(max_long_edge) / long_edge,
            Fraction(max_short_edge) / short_edge,
        )

        target_width = width * scale
        target_height = height * scale

        # round down to the nearest even integer
        # using this instead of round() to prevent upscaling
        return VideoDimensions(
            width=(int(target_width) // 2) * 2,
            height=(int(target_height) // 2) * 2,
        )

    @staticmethod
    def _frame_rate(
        stream: VideoStreamInfo,
        recipe: VideoRecipe,
    ) -> Fraction:
        source_rate = stream.average_frame_rate

        if source_rate is None:
            raise ValueError("Unable to determine source frame rate")

        return min(source_rate, Fraction(recipe.max_frame_rate))

    @classmethod
    def _taget_bit_rate(
        cls,
        *,
        dimensions: VideoDimensions,
        frame_rate: Fraction,
    ) -> int:
        edge = dimensions.short_edge

        reference_edge, reference_rate = cls.REFERENCE_BIT_RATES[0]

        for candidate_edge, candidate_rate in cls.REFERENCE_BIT_RATES:
            if candidate_edge > edge:
                break

            reference_edge = candidate_edge
            reference_rate = candidate_rate

        spatial_scale = Fraction(edge * edge, reference_edge * reference_edge)

        temporal_scale = max(
            Fraction(1),
            frame_rate / 30,
        )

        target = reference_rate * spatial_scale * temporal_scale

        return max(100_000, (int(target) // 1000) * 1000)
