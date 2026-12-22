"""Publication manifests for progressive and adaptive video."""

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from blog_media.manifests.schemas.image_manifest import ImageVariant
from blog_media.manifests.schemas.manifest_schema import (
    ManifestDimensions,
    ManifestSchema,
    MediaManifestBase,
    NonEmptyString,
    PositiveInteger,
    SHA256Digest,
)


class AssetReference(ManifestSchema):
    path: NonEmptyString
    size_bytes: PositiveInteger
    checksum: SHA256Digest


class ProgressiveVideoVariant(AssetReference):
    delivery: Literal["progressive"] = "progressive"
    format: Literal["mp4"] = "mp4"

    dimensions: ManifestDimensions


class AdaptiveVideoVariant(ManifestSchema):
    delivery: Literal["adaptive"] = "adaptive"
    format: Literal["hls"] = "hls"

    playlist_path: NonEmptyString
    size_bytes: PositiveInteger
    checksum: SHA256Digest

    dependencies: Annotated[
        tuple[AssetReference, ...],
        Field(min_length=1),
    ]


type VideoVariant = Annotated[
    ProgressiveVideoVariant | AdaptiveVideoVariant,
    Field(discriminator="delivery"),
]


class CaptionTrackManifest(AssetReference):
    language: NonEmptyString
    label: NonEmptyString
    format: Literal["vtt"] = "vtt"
    default: bool = False


class VideoManifest(MediaManifestBase):
    type: Literal["video"] = "video"

    duration_seconds: Annotated[
        float,
        Field(gt=0, allow_inf_nan=False),
    ]

    variants: Annotated[
        tuple[VideoVariant, ...],
        Field(min_length=1, max_length=1),
    ]

    poster: ImageVariant

    contains_speech: bool
    caption_tracks: tuple[CaptionTrackManifest, ...] = ()

    @model_validator(mode="after")
    def validate_video(self) -> Self:
        self._validate_captions()
        self._validate_playback()
        self._validate_paths()

        return self

    def _validate_captions(self) -> None:
        if self.contains_speech and not self.caption_tracks:
            raise ValueError("Videos containing speech require captions")

        languages: set[str] = set()
        default_count = 0

        for track in self.caption_tracks:
            language = track.language.lower()

            if language in languages:
                raise ValueError("Duplicate caption language")

            languages.add(language)

            if track.default:
                default_count += 1

            if not track.path.endswith(".vtt"):
                raise ValueError("Caption tracks must use WebVTT")

        if default_count > 1:
            raise ValueError("Only one caption track may be the default")

    def _validate_playback(self) -> None:
        variant = self.variants[0]

        if isinstance(variant, ProgressiveVideoVariant):
            if not variant.path.endswith(".mp4"):
                raise ValueError("Progressive playback requires MP4")

            if variant.dimensions != self.dimensions:
                raise ValueError("Progressive video dimensions do not match")

        else:
            if not variant.playlist_path.endswith("/hls/master.m3u8"):
                raise ValueError("Invalid HLS master playlist path")

        if not self.poster.path.endswith(f".{self.poster.format.extension}"):
            raise ValueError("Poster extension does not match format")

    def _validate_paths(self) -> None:
        paths = [self.poster.path]

        variant = self.variants[0]

        if isinstance(variant, ProgressiveVideoVariant):
            paths.append(variant.path)
        else:
            paths.append(variant.playlist_path)

            for dependency in variant.dependencies:
                paths.append(dependency.path)

        for track in self.caption_tracks:
            paths.append(track.path)

        if len(paths) != len(set(paths)):
            raise ValueError("Duplicate video asset paths")

        for path in paths:
            self.validate_asset_path(path)
