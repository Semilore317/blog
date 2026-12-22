"""Convert media processing results into publication manifests."""

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.images.enums.image_format import ImageFormat
from blog_media.images.models.image_derivative import ImageDerivative
from blog_media.images.models.image_processing_result import (
    ImageProcessingResult,
)
from blog_media.manifests.schemas.image_manifest import (
    ImageManifest,
    ImageVariant,
)
from blog_media.manifests.schemas.manifest_schema import (
    EditorialMetadata,
    ManifestDimensions,
)
from blog_media.manifests.schemas.video_manifest import (
    AdaptiveVideoVariant,
    AssetReference,
    CaptionTrackManifest,
    ProgressiveVideoVariant,
    VideoManifest,
    VideoVariant,
)
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.video_processing_result import VideoProcessingResult


class ManifestGenerator:
    @staticmethod
    def from_image(
        *,
        result: ImageProcessingResult,
        metadata: EditorialMetadata,
    ) -> ImageManifest:
        variants = tuple(
            ManifestGenerator._image_variant(derivative) for derivative in result.derivatives
        )

        return ImageManifest.model_validate(
            {
                **metadata.model_dump(),
                "id": result.identity.media_id,
                "asset_version": result.identity.version,
                "dimensions": ManifestDimensions(
                    width=result.source_dimensions.width,
                    height=result.source_dimensions.height,
                ),
                "variants": variants,
            }
        )

    @staticmethod
    def from_video(
        *,
        result: VideoProcessingResult,
        metadata: EditorialMetadata,
    ) -> VideoManifest:
        dimensions = ManifestDimensions(
            width=result.dimensions.width, height=result.dimensions.height
        )

        variant = ManifestGenerator._video_variant(result)

        poster = ImageVariant(
            path=result.poster.object_key,
            format=ImageFormat.WEBP,
            dimensions=ManifestDimensions(
                width=result.poster_dimensions.width,
                height=result.poster_dimensions.height,
            ),
            size_bytes=result.poster.size_bytes,
            checksum=result.poster.checksum,
        )

        captions = tuple(
            CaptionTrackManifest(
                path=track.asset.object_key,
                size_bytes=track.asset.size_bytes,
                checksum=track.asset.checksum,
                language=track.language,
                label=track.label,
                default=track.is_default,
            )
            for track in result.caption_tracks
        )

        return VideoManifest.model_validate(
            {
                **metadata.model_dump(),
                "id": result.identity.media_id,
                "asset_version": result.identity.version,
                "dimensions": dimensions,
                "duration_seconds": float(result.plan.duration_seconds),
                "variants": (variant,),
                "poster": poster,
                "contains_speech": result.contains_speech,
                "caption_tracks": captions,
            }
        )

    @staticmethod
    def _image_variant(
        derivative: ImageDerivative,
    ) -> ImageVariant:
        return ImageVariant(
            path=derivative.object_key,
            format=derivative.format,
            dimensions=ManifestDimensions(
                width=derivative.dimensions.width,
                height=derivative.dimensions.height,
            ),
            size_bytes=derivative.size_bytes,
            checksum=derivative.checksum,
        )

    @staticmethod
    def _video_variant(result: VideoProcessingResult) -> VideoVariant:
        playback = result.playback

        if result.plan.delivery is VideoDelivery.PROGRESSIVE:
            return ProgressiveVideoVariant(
                path=playback.object_key,
                dimensions=ManifestDimensions(
                    width=result.dimensions.width, height=result.dimensions.height
                ),
                size_bytes=playback.size_bytes,
                checksum=playback.checksum,
            )

        return AdaptiveVideoVariant(
            playlist_path=playback.object_key,
            size_bytes=playback.size_bytes,
            checksum=playback.checksum,
            dependencies=tuple(
                ManifestGenerator._asset_reference(asset) for asset in result.hls_dependencies
            ),
        )

    @staticmethod
    def _asset_reference(asset: StagedAsset) -> AssetReference:
        return AssetReference(
            path=asset.object_key,
            size_bytes=asset.size_bytes,
            checksum=asset.checksum,
        )
