from pathlib import Path
from unittest.mock import Mock

import pytest
from assertpy import assert_that
from typer.testing import CliRunner

from blog_media.cli import app
from blog_media.manifests.schemas.image_manifest import ImageManifest
from blog_media.manifests.services.manifest_store import ManifestStore
from blog_media.storage.config.r2_settings import R2Settings


@pytest.fixture
def publication(
    tmp_path: Path,
    image_manifest: ImageManifest,
    asset_content: bytes,
) -> tuple[Path, Path, Path]:
    manifest_path = tmp_path / "image.json"
    staging_root = tmp_path / "staging"

    asset_path = staging_root / image_manifest.variants[0].path

    asset_path.parent.mkdir(parents=True)
    asset_path.write_bytes(asset_content)

    ManifestStore.write(
        manifest=image_manifest,
        destination=manifest_path,
    )

    return manifest_path, staging_root, asset_path


def test_publish_dry_run_requires_no_credentials(
    publication: tuple[Path, Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest_path, staging_root, _ = publication

    settings_loader = Mock(side_effect=AssertionError("Dry run attempted to load R2 credentials"))

    monkeypatch.setattr(
        R2Settings,
        "from_environment",
        settings_loader,
    )

    result = CliRunner().invoke(
        app,
        [
            "publish",
            str(manifest_path),
            "--staging",
            str(staging_root),
            "--dry-run",
        ],
    )

    assert_that(result.exit_code).is_equal_to(0)
    assert_that(result.output).contains("No assets uploaded")

    settings_loader.assert_not_called()


def test_publish_dry_run_rejects_corrupted_asset(
    publication: tuple[Path, Path, Path],
) -> None:
    manifest_path, staging_root, asset_path = publication

    content = bytearray(asset_path.read_bytes())
    content[0] ^= 0xFF

    asset_path.write_bytes(content)

    result = CliRunner().invoke(
        app,
        [
            "publish",
            str(manifest_path),
            "--staging",
            str(staging_root),
            "--dry-run",
        ],
    )

    assert_that(result.exit_code).is_equal_to(1)
    assert_that(result.output).contains("Asset checksum mismatch")
