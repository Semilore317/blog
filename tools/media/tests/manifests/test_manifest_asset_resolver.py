from pathlib import Path

import pytest
from assertpy import assert_that

from blog_media.core.services.asset_staging import AssetStaging
from blog_media.manifests.schemas.image_manifest import ImageManifest
from blog_media.manifests.schemas.video_manifest import ProgressiveVideoVariant, VideoManifest
from blog_media.manifests.services.manifest_asset_resolver import ManifestAssetResolver


@pytest.fixture
def staging(tmp_path: Path) -> AssetStaging:
    return AssetStaging(tmp_path / "staging")


@pytest.fixture
def image_asset_path(
    staging: AssetStaging,
    image_manifest: ImageManifest,
    asset_content: bytes,
) -> Path:
    path = staging.root / image_manifest.variants[0].path

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(asset_content)

    return path


def test_resolver_reconstructs_image_asset(
    staging: AssetStaging,
    image_manifest: ImageManifest,
    image_asset_path: Path,
) -> None:
    resolver = ManifestAssetResolver(staging=staging)

    assets = resolver.resolve(image_manifest)

    assert_that(assets).is_length(1)

    asset = assets[0]
    variant = image_manifest.variants[0]

    assert_that(asset.path).is_equal_to(image_asset_path)
    assert_that(asset.object_key).is_equal_to(variant.path)
    assert_that(asset.content_type).is_equal_to("image/webp")
    assert_that(asset.size_bytes).is_equal_to(variant.size_bytes)
    assert_that(asset.checksum).is_equal_to(variant.checksum)


def test_resolver_rejects_missing_asset(
    staging: AssetStaging,
    image_manifest: ImageManifest,
) -> None:
    resolver = ManifestAssetResolver(staging=staging)

    with pytest.raises(FileNotFoundError, match="Missing staged asset"):
        resolver.resolve(image_manifest)


def test_resolver_rejects_incorrect_asset_size(
    staging: AssetStaging,
    image_manifest: ImageManifest,
    image_asset_path: Path,
) -> None:
    image_asset_path.write_bytes(b"")

    resolver = ManifestAssetResolver(staging=staging)

    with pytest.raises(
        ValueError,
        match="Asset size mismatch",
    ):
        resolver.resolve(image_manifest)


def test_resolver_rejects_corrupted_asset(
    staging: AssetStaging,
    image_manifest: ImageManifest,
    image_asset_path: Path,
) -> None:
    content = bytearray(image_asset_path.read_bytes())
    content[0] ^= 0xFF  # 255

    image_asset_path.write_bytes(content)

    resolver = ManifestAssetResolver(staging=staging)

    with pytest.raises(ValueError, match="Asset checksum mismatch"):
        resolver.resolve(image_manifest)


def test_resolver_reconstructs_progressive_video_assets(
    staging: AssetStaging,
    video_manifest: VideoManifest,
    asset_content: bytes,
) -> None:
    variant = video_manifest.variants[0]

    assert isinstance(variant, ProgressiveVideoVariant)

    references = (
        video_manifest.poster,
        variant,
    )

    for reference in references:
        path = staging.root / reference.path

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(asset_content)

    resolver = ManifestAssetResolver(staging=staging)

    assets = resolver.resolve(video_manifest)

    assert_that(assets).is_length(2)

    content_types = [asset.content_type for asset in assets]

    assert_that(content_types).contains("image/webp", "video/mp4")
