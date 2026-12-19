"""Processing policies for publication video."""

from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar

from blog_media.core.services.asset_hasher import ProcessingRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.enums.x264_preset import X264Preset


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoRecipe:
    VIDEO_ENCODER: ClassVar[str] = "libx264"
    AUDIO_ENCODER: ClassVar[str] = "aac"
    PIXEL_FORMAT: ClassVar[str] = "yuv420p"
    HLS_VIDEO_THREADS: ClassVar[int] = 1
    POSTER_MAX_LONG_EDGE: ClassVar[int] = 1280
    POSTER_WEBP_QUALITY: ClassVar[int] = 82

    max_long_edge: int = 1920
    max_short_edge: int = 1080
    max_frame_rate: int = 60
    poster_timestamp_ms: int = 0

    crf: int = 23
    preset: X264Preset = X264Preset.MEDIUM

    audio_bit_rate: int = 128_000
    audio_sample_rate: int = 48_000

    adaptive_threshold_seconds: int = 60
    segment_duration_seconds: int = 4

    rendition_short_edges: tuple[int, ...] = (360, 480, 720, 1080)

    def __post_init__(self) -> None:
        self._validate_dimensions()
        self._validate_encoding()
        self._validate_audio()
        self._validate_delivery()

        if type(self.poster_timestamp_ms) is not int or self.poster_timestamp_ms < 0:
            raise ValueError("Poster timestamp must be a non-negative integer")

    def delivery_for(self, duration_seconds: Decimal) -> VideoDelivery:
        if not duration_seconds.is_finite() or duration_seconds <= 0:
            raise ValueError("Video duration must be finite and positive")

        if duration_seconds >= self.adaptive_threshold_seconds:
            return VideoDelivery.ADAPTIVE

        return VideoDelivery.PROGRESSIVE

    def to_processing_recipe(self) -> ProcessingRecipe:
        return {
            "kind": "video",
            "recipe_revision": 1,
            "video_encoder": self.VIDEO_ENCODER,
            "audio_encoder": self.AUDIO_ENCODER,
            "pixel_format": self.PIXEL_FORMAT,
            "max_long_edge": self.max_long_edge,
            "max_short_edge": self.max_short_edge,
            "max_frame_rate": self.max_frame_rate,
            "crf": self.crf,
            "preset": self.preset.value,
            "audio_bit_rate": self.audio_bit_rate,
            "audio_sample_rate": self.audio_sample_rate,
            "adaptive_threshold_seconds": (self.adaptive_threshold_seconds),
            "segment_duration_seconds": self.segment_duration_seconds,
            "rendition_short_edges": list(self.rendition_short_edges),
            "allow_upscaling": False,
            "metadata_policy": "strip_source_metadata",
            "orientation_policy": "normalize",
            "progressive_fast_start": True,
            "rendition_planner_revision": 1,
            "dimension_rounding": "floor_even",
            "sample_aspect_ratio_policy": "normalize",
            "missing_sample_aspect_ratio": "assume_square",
            "frame_rate_policy": "constant_capped_average",
            "progressive_encoder_revision": 1,
            "scaling-filter": "lanczos",
            "hls_encoder_revision": 1,
            "hls_segment_type": "fmp4",
            "hls_max_bitrate_multiplier": 1.5,
            "hls_buffer_duration_seconds": 2,
            "hls_keyframe_policy": "aligned_closed_gop",
            "hls_video_threads": self.HLS_VIDEO_THREADS,
            "poster_generator_revision": 1,
            "poster_timestamp_ms": self.poster_timestamp_ms,
            "poster_max_long_edge": self.POSTER_MAX_LONG_EDGE,
            "poster_format": "webp",
            "poster_webp_quality": self.POSTER_WEBP_QUALITY,
        }

    def _validate_dimensions(self) -> None:
        self._require_positive_integer(self.max_long_edge, "Maximum long edge")
        self._require_positive_integer(self.max_short_edge, "Maximum short edge")

        if self.max_short_edge > self.max_long_edge:
            raise ValueError("Short edge cannot exceed long edge")

        if self.max_long_edge % 2 or self.max_short_edge % 2:
            raise ValueError("Maximum dimensions must be even")

        self._require_positive_integer(self.max_frame_rate, "Maximum frame rate")

    def _validate_encoding(self) -> None:
        if type(self.crf) is not int or not 0 <= self.crf <= 51:
            raise ValueError("CRF must be an integer between 0 and 51")

    def _validate_audio(self) -> None:
        self._require_positive_integer(
            self.audio_bit_rate,
            "Audio bitrate",
        )

        self._require_positive_integer(
            self.audio_sample_rate,
            "Audio sample rate",
        )

    def _validate_delivery(self) -> None:
        self._require_positive_integer(
            self.adaptive_threshold_seconds, "Adaptive delivery threshold"
        )

        self._require_positive_integer(self.segment_duration_seconds, "Segment duration")

        if self.segment_duration_seconds >= self.adaptive_threshold_seconds:
            raise ValueError(
                "Segment duration must be shorter than the adaptive delivery threshold"
            )

        if not self.rendition_short_edges:
            raise ValueError("At least one rendition is required")

        for edge in self.rendition_short_edges:
            self._require_positive_integer(edge, "Rendition short edge")

            if edge % 2:
                raise ValueError("Rendition dimensions must be even")

            if edge > self.max_short_edge:
                raise ValueError("Rendition exceeds max short edge")

        if tuple(sorted(set(self.rendition_short_edges))) != self.rendition_short_edges:
            raise ValueError("Rendition short edges must be unique and ascending")

    @staticmethod
    def _require_positive_integer(value: int, name: str) -> None:
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
