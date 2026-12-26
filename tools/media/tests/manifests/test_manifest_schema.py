import pytest
from assertpy import assert_that
from pydantic import ValidationError

from blog_media.manifests.schemas.image_manifest import ImageManifest
from blog_media.manifests.schemas.manifest_schema import ManifestDimensions


def test_valid_image_manifest(
    image_manifest: ImageManifest,
) -> None:
    assert_that(image_manifest.type).is_equal_to("image")
    assert_that(image_manifest.version).is_equal_to(1)
    assert_that(image_manifest.variants).is_length(1)
    assert_that(image_manifest.dimensions.width).is_equal_to(1920)


def test_manifest_rejects_empty_alternative_text(
    image_manifest: ImageManifest,
) -> None:
    data = image_manifest.model_dump()
    data["alternative_text"] = ""

    with pytest.raises(ValidationError):
        ImageManifest.model_validate(data)


def test_manifest_rejects_empty_variants(image_manifest: ImageManifest) -> None:
    data = image_manifest.model_dump()
    data["variants"] = ()

    with pytest.raises(ValidationError):
        ImageManifest.model_validate(data)


def test_manifest_rejects_duplicate_variants(image_manifest: ImageManifest) -> None:
    variant = image_manifest.variants[0]

    data = image_manifest.model_dump()
    data["variants"] = (variant, variant)

    with pytest.raises(
        ValidationError,
        match="Duplicate image variant path",
    ):
        ImageManifest.model_validate(data)


def test_manifest_rejects_unrelated_asset_path(image_manifest: ImageManifest) -> None:
    variant = image_manifest.variants[0].model_copy(update={"path": "unrelated/image.webp"})

    data = image_manifest.model_dump()
    data["variants"] = (variant,)

    with pytest.raises(
        ValidationError,
        match="Asset path does not belong to this media version",
    ):
        ImageManifest.model_validate(data)


def test_manifest_rejects_upscaled_variant(
    image_manifest: ImageManifest,
) -> None:
    variant = image_manifest.variants[0].model_copy(
        update={
            "dimensions": ManifestDimensions(
                width=3840,
                height=2160,
            ),
        },
    )

    data = image_manifest.model_dump()
    data["variants"] = (variant,)

    with pytest.raises(
        ValidationError,
        match="Image variants must not upscale the original",
    ):
        ImageManifest.model_validate(data)
