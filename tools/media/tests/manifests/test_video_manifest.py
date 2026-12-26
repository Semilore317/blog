import hashlib

import pytest
from assertpy import assert_that
from pydantic import ValidationError

from blog_media.manifests.schemas.manifest_schema import ManifestDimensions
from blog_media.manifests.schemas.video_manifest import CaptionTrackManifest, VideoManifest


def test_valid_video_manifest(video_manifest: VideoManifest) -> None:
    assert_that(video_manifest.type).is_equal_to("video")
    assert_that(video_manifest.duration_seconds).is_equal_to(10.0)
    assert_that(video_manifest.variants).is_length(1)
    assert_that(video_manifest.contains_speech).is_false()


def test_video_manifest_rejects_speech_without_caption(video_manifest: VideoManifest) -> None:
    data = video_manifest.model_dump()
    data["contains_speech"] = True

    with pytest.raises(
        ValidationError,
        match="Videos containing speech require captions",
    ):
        VideoManifest.model_validate(data)


def test_video_manifest_accepts_speech_with_captions(video_manifest: VideoManifest) -> None:
    content = b"WEBVTT\n\n00:00.000 --> 00:01.000\nTest caption\n"

    prefix = f"media/{video_manifest.id}/{video_manifest.asset_version}"

    caption = CaptionTrackManifest(
        path=f"{prefix}/captions/en.vtt",
        size_bytes=len(content),
        checksum=hashlib.sha256(content).hexdigest(),
        language="en",
        label="English",
        default=True,
    )

    data = video_manifest.model_dump()
    data["contains_speech"] = True
    data["caption_tracks"] = (caption,)

    result = VideoManifest.model_validate(data)

    assert_that(result.contains_speech).is_true()
    assert_that(result.caption_tracks).is_length(1)
    assert_that(result.caption_tracks[0].language).is_equal_to("en")


def test_video_manifest_rejects_invalid_duration(video_manifest: VideoManifest) -> None:
    data = video_manifest.model_dump()
    data["duration_seconds"] = 0.0

    with pytest.raises(ValidationError):
        VideoManifest.model_validate(data)


def test_video_manifest_rejects_mismatched_dimensions(video_manifest: VideoManifest) -> None:
    variant = video_manifest.variants[0].model_copy(
        update={
            "dimensions": ManifestDimensions(
                width=640,
                height=480,
            ),
        },
    )

    data = video_manifest.model_dump()
    data["variants"] = (variant,)

    with pytest.raises(ValidationError, match="Progressive video dimensions do not match"):
        VideoManifest.model_validate(data)
