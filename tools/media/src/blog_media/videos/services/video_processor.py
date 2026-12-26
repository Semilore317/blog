"""Orchestrate publication video processing and immutable staging."""

import hashlib
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.models.staged_asset import StagedAsset
from blog_media.core.services.asset_hasher import AssetHasher, JsonValue
from blog_media.core.services.asset_staging import AssetStaging
from blog_media.images.config.image_recipe import ImageRecipe
from blog_media.images.services.image_environment import ImageEnvironment
from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.enums.video_delivery import VideoDelivery
from blog_media.videos.models.caption_track import CaptionTrack
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.models.hls_encoding_result import HLSEncodingResult
from blog_media.videos.models.staged_caption_track import StagedCaptionTrack
from blog_media.videos.models.video_captions import VideoCaptions
from blog_media.videos.models.video_processing_plan import VideoProcessingPlan
from blog_media.videos.models.video_processing_result import VideoProcessingResult
from blog_media.videos.models.video_rendition import VideoRendition
from blog_media.videos.models.video_toolchain import VideoToolchain
from blog_media.videos.services.ffmpeg_executor import FFmpegExecutor
from blog_media.videos.services.hls_rendition_encoder import HLSRenditionEncoder
from blog_media.videos.services.hls_video_encoder import HLSVideoEncoder
from blog_media.videos.services.progressive_video_encoder import (
    ProgressiveVideoEncoder,
)
from blog_media.videos.services.video_codec_inspector import VideoCodecInspector
from blog_media.videos.services.video_inspector import VideoInspector
from blog_media.videos.services.video_poster_generator import VideoPosterGenerator
from blog_media.videos.services.video_rendition_planner import VideoRenditionPlanner
from blog_media.videos.services.webvtt_validator import WebVTTValidator


class VideoProcessor:
    __slots__ = (
        "_hls_encoder",
        "_inspector",
        "_poster_generator",
        "_progressive_encoder",
        "_staging",
        "_toolchain",
    )

    def __init__(
        self,
        *,
        staging: AssetStaging,
        toolchain: VideoToolchain,
    ) -> None:
        self._staging = staging
        self._toolchain = toolchain

        executor = FFmpegExecutor(toolchain=toolchain)

        self._inspector = VideoInspector(
            toolchain=toolchain,
        )

        self._progressive_encoder = ProgressiveVideoEncoder(
            executor=executor,
        )

        self._poster_generator = VideoPosterGenerator(
            executor=executor,
        )

        self._hls_encoder = HLSVideoEncoder(
            rendition_encoder=HLSRenditionEncoder(
                executor=executor,
            ),
            codec_inspector=VideoCodecInspector(
                toolchain=toolchain,
            ),
        )

    def process(
        self,
        *,
        source: Path,
        media_id: UUID,
        recipe: VideoRecipe,
        captions: VideoCaptions,
        timeout_seconds: float,
        on_plan: Callable[[VideoProcessingPlan], None] | None = None,
        on_progress: Callable[[VideoRendition, EncodingProgress], None] | None = None,
    ) -> VideoProcessingResult:
        source = source.resolve(strict=True)

        source_hash = AssetHasher.hash_file(source)

        probe = self._inspector.inspect(source)

        plan = VideoRenditionPlanner.plan(
            probe=probe,
            recipe=recipe,
        )

        if captions.contains_speech and plan.audio_stream_index is None:
            raise ValueError("Speech-based video requires an audio stream")

        validated_captions = tuple(
            (
                track,
                WebVTTValidator.validate(
                    source=track.source,
                    duration_seconds=plan.duration_seconds,
                ),
            )
            for track in captions.tracks
        )

        identity = self._create_identity(
            media_id=media_id,
            source_hash=source_hash,
            recipe=recipe,
            captions=captions,
            validated_captions=validated_captions,
        )

        if on_plan is not None:
            on_plan(plan)

        self._staging.root.mkdir(
            parents=True,
            exist_ok=True,
        )

        with TemporaryDirectory(
            prefix=".video-",
            dir=self._staging.root,
        ) as directory:
            working = Path(directory)

            video_path = working / "video.mp4"
            poster_path = working / "poster.webp"

            hls_result: HLSEncodingResult | None = None

            if plan.delivery is VideoDelivery.PROGRESSIVE:
                rendition = plan.renditions[0]

                # Adapt the encoder's progress callback to also
                # identify the rendition currently being encoded.
                def report(progress: EncodingProgress) -> None:
                    if on_progress is not None:
                        on_progress(rendition, progress)

                self._progressive_encoder.encode(
                    source=source,
                    destination=video_path,
                    plan=plan,
                    recipe=recipe,
                    timeout_seconds=timeout_seconds,
                    on_progress=report,
                )

                self._validate_encoded_video(
                    source=video_path,
                    plan=plan,
                    rendition=rendition,
                    recipe=recipe,
                )

            else:
                hls_result = self._hls_encoder.encode(
                    source=source,
                    destination=working / "hls",
                    plan=plan,
                    recipe=recipe,
                    timeout_per_rendition_seconds=timeout_seconds,
                    on_progress=on_progress,
                )

                for variant in hls_result.variants:
                    self._validate_encoded_video(
                        source=variant.media.path,
                        plan=plan,
                        rendition=variant.rendition,
                        recipe=recipe,
                        measured_duration=variant.media.duration_seconds,
                    )

            poster_dimensions = self._poster_generator.generate(
                source=source,
                destination=poster_path,
                plan=plan,
                recipe=recipe,
                timeout_seconds=timeout_seconds,
            )

            # Ensure the generated assets still correspond to the
            # source content from which their version was derived.
            if AssetHasher.hash_file(source) != source_hash:
                raise RuntimeError("Source video changed during processing")

            hls_dependencies: tuple[StagedAsset, ...] = ()

            if hls_result is None:
                playback = self._staging.finalize_asset(
                    temporary=video_path,
                    identity=identity,
                    relative_path="video.mp4",
                    content_type="video/mp4",
                )

            else:
                playback, hls_dependencies = self._stage_hls(
                    working=working,
                    identity=identity,
                    result=hls_result,
                )

            poster = self._staging.finalize_asset(
                temporary=poster_path,
                identity=identity,
                relative_path="poster.webp",
                content_type="image/webp",
            )

            caption_tracks = self._stage_captions(
                working=working,
                identity=identity,
                validated_captions=validated_captions,
            )

        return VideoProcessingResult(
            identity=identity,
            plan=plan,
            playback=playback,
            poster=poster,
            poster_dimensions=poster_dimensions,
            contains_speech=captions.contains_speech,
            caption_tracks=caption_tracks,
            hls_dependencies=hls_dependencies,
        )

    def _create_identity(
        self,
        *,
        media_id: UUID,
        source_hash: str,
        recipe: VideoRecipe,
        captions: VideoCaptions,
        validated_captions: tuple[tuple[CaptionTrack, bytes], ...],
    ) -> AssetIdentity:
        effective_recipe = recipe.to_processing_recipe()

        effective_recipe["video_environment"] = self._toolchain.to_processing_recipe()

        effective_recipe["image_environment"] = ImageEnvironment.describe()

        effective_recipe["poster_webp_method"] = ImageRecipe.WEBP_METHOD

        effective_recipe["contains_speech"] = captions.contains_speech

        caption_metadata: list[JsonValue] = []

        for track, content in validated_captions:
            caption_metadata.append(
                {
                    "language": track.language,
                    "label": track.label,
                    "default": track.is_default,
                    "checksum": hashlib.sha256(content).hexdigest(),
                }
            )

        effective_recipe["caption_tracks"] = caption_metadata

        return AssetIdentity(
            media_id=media_id,
            version=AssetHasher.asset_version(
                source_hash,
                effective_recipe,
            ),
        )

    def _validate_encoded_video(
        self,
        *,
        source: Path,
        plan: VideoProcessingPlan,
        rendition: VideoRendition,
        recipe: VideoRecipe,
        measured_duration: Decimal | None = None,
    ) -> None:
        probe = self._inspector.inspect(source)

        video = probe.primary_video
        audio = probe.primary_audio

        if video is None:
            raise RuntimeError("Encoded output contains no video stream")

        if video.codec_name != "h264":
            raise RuntimeError("Unexpected output video codec")

        if video.pixel_format != recipe.PIXEL_FORMAT:
            raise RuntimeError("Unexpected output pixel format")

        if (video.width, video.height) != rendition.dimensions.as_tuple():
            raise RuntimeError("Encoded video dimensions do not match plan")

        expected_rate = rendition.frame_rate
        actual_rate = video.average_frame_rate

        if actual_rate != expected_rate:
            valid_hls_rate = (
                plan.delivery is VideoDelivery.ADAPTIVE
                and video.base_frame_rate == expected_rate
                and actual_rate is not None
                and abs(actual_rate - expected_rate) * 1000 <= expected_rate
            )

        valid_hls_rate = True

        if not valid_hls_rate:
            raise RuntimeError(
                f"Encoded frame rate does not match plan: "
                f"expected  {expected_rate}"
                f"average {actual_rate}"
                f"base {video.base_frame_rate}"
            )

        if video.rotation_degrees != 0 or video.sample_aspect_ratio != 1:
            raise RuntimeError("Encoded video orientation or SAR is invalid")

        if plan.audio_stream_index is None:
            if audio is not None:
                raise RuntimeError("Unexpected output audio stream")

        elif audio is None:
            raise RuntimeError("Expected audio stream is missing")

        elif audio.codec_name != "aac":
            raise RuntimeError("Unexpected output audio codec")

        elif audio.sample_rate != recipe.audio_sample_rate:
            raise RuntimeError("Unexpected output audio sample rate")

        duration = (
            measured_duration if measured_duration is not None else probe.container.duration_seconds
        )

        if duration is None:
            raise RuntimeError("Encoded video duration is unavailable")

        frame_duration = Decimal(rendition.frame_rate.denominator) / rendition.frame_rate.numerator

        tolerance = max(
            Decimal("0.1"),
            frame_duration,
        )

        if abs(duration - plan.duration_seconds) > tolerance:
            raise RuntimeError("Encoded video duration differs from plan")

    def _stage_hls(
        self,
        *,
        working: Path,
        identity: AssetIdentity,
        result: HLSEncodingResult,
    ) -> tuple[StagedAsset, tuple[StagedAsset, ...]]:
        dependencies: list[StagedAsset] = []

        # Preserve relative paths so that playlist references remain valid
        # after moving the generated assets into immutable storage.
        def stage(
            path: Path,
            content_type: str,
        ) -> StagedAsset:
            return self._staging.finalize_asset(
                temporary=path,
                identity=identity,
                relative_path=path.relative_to(working).as_posix(),
                content_type=content_type,
            )

        for variant in result.variants:
            media = variant.media

            dependencies.append(
                stage(
                    media.initialization_path,
                    "video/mp4",
                )
            )

            for segment in media.segments:
                dependencies.append(
                    stage(
                        segment.path,
                        "video/iso.segment",
                    )
                )

            dependencies.append(
                stage(
                    media.path,
                    "application/vnd.apple.mpegurl",
                )
            )

        master = stage(
            result.master_playlist,
            "application/vnd.apple.mpegurl",
        )

        return master, tuple(dependencies)

    def _stage_captions(
        self,
        *,
        working: Path,
        identity: AssetIdentity,
        validated_captions: tuple[tuple[CaptionTrack, bytes], ...],
    ) -> tuple[StagedCaptionTrack, ...]:
        tracks: list[StagedCaptionTrack] = []

        for track, content in validated_captions:
            temporary = working / track.relative_path

            temporary.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            temporary.write_bytes(content)

            asset = self._staging.finalize_asset(
                temporary=temporary,
                identity=identity,
                relative_path=track.relative_path,
                content_type="text/vtt",
            )

            tracks.append(
                StagedCaptionTrack(
                    asset=asset,
                    language=track.language,
                    label=track.label,
                    is_default=track.is_default,
                )
            )

        return tuple(tracks)
