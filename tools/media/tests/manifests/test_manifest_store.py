from pathlib import Path
from uuid import uuid4

import pytest
from assertpy import assert_that
from pydantic import ValidationError

from blog_media.manifests.schemas.image_manifest import ImageManifest
from blog_media.manifests.schemas.video_manifest import VideoManifest
from blog_media.manifests.services.manifest_store import ManifestStore


def test_image_manifest_round_trip(
    tmp_path: Path,
    image_manifest: ImageManifest,
) -> None:
    destination = tmp_path / "image.json"

    written = ManifestStore.write(
        manifest=image_manifest,
        destination=destination,
    )

    result = ManifestStore.read(destination)

    assert_that(written).is_true()
    assert_that(result).is_equal_to(image_manifest)


def test_video_manifest_round_trip(tmp_path: Path, video_manifest: VideoManifest) -> None:
    destination = tmp_path / "video.json"

    written = ManifestStore.write(
        manifest=video_manifest,
        destination=destination,
    )

    result = ManifestStore.read(destination)

    assert_that(written).is_true()
    assert_that(result).is_equal_to(video_manifest)


def test_manifest_store_does_not_rewrite_unchanged_manifest(
    tmp_path: Path, image_manifest: ImageManifest
) -> None:
    destination = tmp_path / "image.json"

    ManifestStore.write(manifest=image_manifest, destination=destination)

    original_content = destination.read_bytes()
    original_mtime = destination.stat().st_mtime_ns

    written = ManifestStore.write(
        manifest=image_manifest,
        destination=destination,
    )

    assert_that(written).is_false()
    assert_that(destination.read_bytes()).is_equal_to(original_content)
    assert_that(destination.stat().st_mtime_ns).is_equal_to(original_mtime)


def test_manifest_store_accepts_metadata_update(
    tmp_path: Path,
    image_manifest: ImageManifest,
) -> None:
    destination = tmp_path / "image.json"

    ManifestStore.write(
        manifest=image_manifest,
        destination=destination,
    )

    updated = image_manifest.model_copy(update={"caption": "Updated caption"})

    written = ManifestStore.write(
        manifest=updated,
        destination=destination,
    )

    result = ManifestStore.read(destination)

    assert_that(written).is_true()
    assert_that(result).is_equal_to(updated)
    assert_that(result.id).is_equal_to(image_manifest.id)
    assert_that(result.asset_version).is_equal_to(image_manifest.asset_version)


def test_manifest_store_rejects_unrelated_media(
    tmp_path: Path,
    image_manifest: ImageManifest,
) -> None:
    destination = tmp_path / "image.json"

    ManifestStore.write(
        manifest=image_manifest,
        destination=destination,
    )

    new_id = uuid4()

    variant = image_manifest.variants[0].model_copy(
        update={
            "path": (f"media/{new_id}/{image_manifest.asset_version}/480.webp"),
        },
    )

    data = image_manifest.model_dump()
    data["id"] = new_id
    data["variants"] = (variant,)

    unrelated = ImageManifest.model_validate(data)

    with pytest.raises(
        ValueError,
        match="Cannot replace an unrelated media manifest",
    ):
        ManifestStore.write(
            manifest=unrelated,
            destination=destination,
        )

    assert_that(ManifestStore.read(destination)).is_equal_to(image_manifest)


def test_manifest_store_rejects_invalid_extension(
    tmp_path: Path, image_manifest: ImageManifest
) -> None:
    destination = tmp_path / "image.txt"

    with pytest.raises(
        ValueError,
        match="Manifest destination must be a JSON file",
    ):
        ManifestStore.write(
            manifest=image_manifest,
            destination=destination,
        )

    assert_that(destination.exists()).is_false()


def test_manifest_store_rejects_invalid_json(tmp_path: Path) -> None:
    source = tmp_path / "invalid.json"
    source.write_text("{invalid json}")

    with pytest.raises(ValidationError):
        ManifestStore.read(source)
