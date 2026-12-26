import hashlib
from pathlib import Path
from uuid import uuid4

import pytest
from assertpy import assert_that

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.services.asset_staging import AssetStaging


@pytest.fixture
def identity() -> AssetIdentity:
    return AssetIdentity(media_id=uuid4(), version="a" * 64)


@pytest.fixture
def staging(tmp_path: Path) -> AssetStaging:
    return AssetStaging(tmp_path / "staging")


def test_destination_resolves_asset_path(
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    relative_path = "images/480.webp"

    destination = staging.destination(identity, relative_path)

    assert_that(destination).is_equal_to(staging.root / identity.prefix / relative_path)


def test_prepare_creates_parent_directories(
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    destination = staging.prepare(identity, "hls/720p/segment.m4s")

    assert_that(destination.parent.is_dir()).is_true()
    assert_that(destination.exists()).is_false()


def test_finalize_asset_preserves_content_and_metadata(
    tmp_path: Path,
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    content = b"generated media asset"
    temporary = tmp_path / "temporary.webp"
    temporary.write_bytes(content)

    asset = staging.finalize_asset(
        temporary=temporary,
        identity=identity,
        relative_path="480.webp",
        content_type="image/webp",
    )

    assert_that(asset.path.is_file()).is_true()
    assert_that(asset.path.read_bytes()).is_equal_to(content)
    assert_that(asset.size_bytes).is_equal_to(len(content))
    assert_that(asset.content_type).is_equal_to("image/webp")
    assert_that(asset.checksum).is_equal_to(hashlib.sha256(content).hexdigest())
    assert_that(asset.object_key).is_equal_to(identity.object_key("480.webp"))


def test_finalize_accepts_identical_existing_asset(
    tmp_path: Path,
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    first = tmp_path / "first.webp"
    second = tmp_path / "seconds.webp"
    first.write_bytes(b"identical content")
    second.write_bytes(b"identical content")

    first_result = staging.finalize(temporary=first, identity=identity, relative_path="480.webp")
    second_result = staging.finalize(temporary=second, identity=identity, relative_path="480.webp")

    assert_that(first_result).is_equal_to(second_result)
    assert_that(second_result.read_bytes()).is_equal_to(b"identical content")


def test_finalize_rejects_conflicting_existing_asset(
    tmp_path: Path,
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    first = tmp_path / "first.webp"
    second = tmp_path / "second.webp"

    first.write_bytes(b"Original content")
    second.write_bytes(b"conflicting content")

    destination = staging.finalize(
        temporary=first,
        identity=identity,
        relative_path="480.webp",
    )

    with pytest.raises(
        FileExistsError,
        match="Immutable asset conflict",
    ):
        staging.finalize(temporary=second, identity=identity, relative_path="480.webp")

    assert_that(destination.read_bytes()).is_equal_to(b"Original content")


def test_destination_rejects_symlink_escape(
    tmp_path: Path,
    staging: AssetStaging,
    identity: AssetIdentity,
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()

    asset_directory = staging.root / identity.prefix
    asset_directory.mkdir(parents=True)

    symlink = asset_directory / "escape"
    symlink.symlink_to(outside, target_is_directory=True)

    with pytest.raises(
        ValueError,
        match="Asset destination escapes staging directory",
    ):
        staging.destination(identity, "escape/file.webp")
