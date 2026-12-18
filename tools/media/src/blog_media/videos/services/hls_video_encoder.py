"""Coordinate the encoding of an adaptive HLS rendition ladder."""

from collections.abc import Callable
from pathlib import Path

from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.hls_encoding_result import HLSEncodingResult
from blog_media.videos.models.hls_variant import HLSVariant
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.models.video_rendition import VideoRendition
from blog_media.videos.parsers.hls_media_playlist_parser import (
    HLSMediaPlaylistParser,
)
from blog_media.videos.services.hls_master_playlist_writer import (
    HLSMasterPlaylistWriter,
)
from blog_media.videos.services.hls_rendition_encoder import HLSRenditionEncoder
from blog_media.videos.services.video_codec_inspector import VideoCodecInspector


class HLSVideoEncoder:
    __slots__ = ("_codec_inspector", "_rendition_encoder")

    def __init__(
        self,
        *,
        rendition_encoder: HLSRenditionEncoder,
        codec_inspector: VideoCodecInspector,
    ) -> None:
        self._rendition_encoder = rendition_encoder
        self._codec_inspector = codec_inspector

    def encode(
        self,
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        recipe: VideoRecipe,
        timeout_per_rendition_seconds: float,
        on_progress: Callable[[VideoRendition, EncodingProgress], None] | None = None,
    ) -> HLSEncodingResult:
        if plan.delivery is not VideoDelivery.ADAPTIVE:
            raise ValueError("Expected an adaptive video processing plan")

        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError("Source must be a regular file")

        destination.mkdir(parents=True, exist_ok=False)
        destination = destination.resolve()

        variants: list[HLSVariant] = []

        for rendition in plan.renditions:
            variant = self._encode_variant(
                source=source,
                destination=destination / rendition.name,
                plan=plan,
                rendition=rendition,
                recipe=recipe,
                timeout_seconds=timeout_per_rendition_seconds,
                on_progress=on_progress,
            )

            variants.append(variant)

        self._validate_alignment(tuple(variants))

        master = HLSMasterPlaylistWriter.write(
            destination=destination / "master.m3u8",
            variants=tuple(variants),
        )

        return HLSEncodingResult(
            master_playlist=master,
            variants=tuple(variants),
        )

    def _encode_variant(
        self,
        *,
        source: Path,
        destination: Path,
        plan: VideoProcessingPlan,
        rendition: VideoRendition,
        recipe: VideoRecipe,
        timeout_seconds: float,
        on_progress: Callable[[VideoRendition, EncodingProgress], None] | None,
    ) -> HLSVariant:
        def report(progress: EncodingProgress) -> None:
            if on_progress is not None:
                on_progress(rendition, progress)

        self._rendition_encoder.encode(
            source=source,
            destination=destination,
            plan=plan,
            rendition=rendition,
            recipe=recipe,
            timeout_seconds=timeout_seconds,
            on_progress=report,
        )

        media = HLSMediaPlaylistParser.parse(destination / "index.m3u8")

        codecs = self._codec_inspector.inspect(media.initialization_path)

        expected_codec_count = 1 if plan.audio_stream_index is None else 2

        if len(codecs) != expected_codec_count:
            raise ValueError("Unexpected HLS audio configuration")

        return HLSVariant(
            rendition=rendition,
            media=media,
            codecs=codecs,
        )

    @staticmethod
    def _validate_alignment(
        variants: tuple[HLSVariant, ...],
    ) -> None:
        reference = tuple(segment.duration_seconds for segment in variants[0].media.segments)

        for variant in variants[1:]:
            durations = tuple(segment.duration_seconds for segment in variant.media.segments)

            if durations != reference:
                raise ValueError(
                    f"HLS rendition {variant.rendition.name} has inconsistent segment boundaries"
                )
