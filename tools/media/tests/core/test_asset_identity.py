import hashlib
from pathlib import Path
from uuid import uuid4

import pytest
from assertpy import assert_that

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.services.asset_hasher import AssetHasher


def test_identity_prefix_contains_media_id_and_version() -> None:
    media_id = uuid4()
    version = "a" * 64

    identity = AssetIdentity(
        media_id=media_id,
        version=version,
    )

    assert_that(identity.prefix).is_equal_to(
        f"media/{media_id}/{version}"
    )


def test_object_key_preserves_relative_path() -> None:
    identity = AssetIdentity(
        media_id=uuid4(),
        version="a" * 64,
    )

    result = identity.object_key("hls/720p/segment_001.m4s")

    assert_that(result).is_equal_to(
        f"{identity.prefix}/hls/720p/segment_001.m4s"
    )


def test_identity_from_source(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"test media")
    media_id = uuid4()
    source_hash = hashlib.sha256(b"test media").hexdigest()
    expected_version = AssetHasher.asset_version(
        source_hash,
        {"quality": 80},
    )

    identity = AssetIdentity.from_source(
        media_id=media_id,
        source=source,
        recipe={"quality": 80},
    )

    assert_that(identity.media_id).is_equal_to(media_id)
    assert_that(identity.version).is_equal_to(expected_version)

@pytest.mark.parametrize(
    "version",
    [
        "",
        "abc",
        "a" * 63,
        "a" * 65,
        "g" * 64,
        "A" * 64,
    ],
)
def test_identity_rejects_invalid_version(
    version: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="Asset version must be a lowercase SHA-256 digest",
    ):
        AssetIdentity(
            media_id=uuid4(),
            version=version,
        )
