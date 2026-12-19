"""Result of a complete video processing operation."""

from dataclasses import dataclass

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.models.staged_asset import StagedAsset
from blog_media.images.models.image_dimensions import ImageDimensions
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.staged_caption_track import StagedCaptionTrack
from blog_media.videos.models.video_dimensions import VideoDimensions
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoProcessingResult:
    identity: AssetIdentity
    plan: VideoProcessingPlan

    playback: StagedAsset
    poster: StagedAsset
    poster_dimensions: ImageDimensions

    contains_speech: bool

    caption_tracks: tuple[StagedCaptionTrack, ...] = ()
    hls_dependencies: tuple[StagedAsset, ...] = ()

    def __post_init__(self) -> None:
        if self.plan.delivery is VideoDelivery.ADAPTIVE and not self.hls_dependencies:
            raise ValueError("Adaptive delivery requires HLS dependencies")

        if self.plan.delivery is VideoDelivery.PROGRESSIVE and self.hls_dependencies:
            raise ValueError("Progressive delivery cannot contain HLS dependencies")

        if self.contains_speech and not self.caption_tracks:
            raise ValueError("Speech-based video requires captions")

        keys = tuple(asset.object_key for asset in self.assets)

        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate generated assets keys")

        if any(not key.startswith(f"{self.identity.prefix}/") for key in keys):
            raise ValueError("Asset does not belong to this media version")

    @property
    def dimensions(self) -> VideoDimensions:
        return max(
            self.plan.renditions,
            key=lambda rendition: rendition.dimensions.pixel_count,
        ).dimensions

    @property
    def assets(self) -> tuple[StagedAsset, ...]:
        return (
            self.playback,
            self.poster,
            *self.hls_dependencies,
            *(track.asset for track in self.caption_tracks),
        )

    @property
    def total_size_bytes(self) -> int:
        return sum(asset.size_bytes for asset in self.assets)
