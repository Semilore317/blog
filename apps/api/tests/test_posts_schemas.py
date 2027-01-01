from typing import TypedDict
from uuid import uuid4

import pytest
from assertpy import assert_that
from pydantic import ValidationError

from blog_api.posts.schemas import PostManifestRequest


class ManifestPostPayload(TypedDict):
    id: str
    slug: str
    title: str
    status: str


class ManifestPayload(TypedDict):
    schemaVersion: int
    releaseNumber: int
    manifestVersion: str
    posts: list[ManifestPostPayload]


@pytest.fixture
def valid_manifest() -> ManifestPayload:
    return {
        "schemaVersion": 1,
        "releaseNumber": 1,
        "manifestVersion": f"sha256:{'a' * 64}",
        "posts": [
            {
                "id": str(uuid4()),
                "slug": "building-bristle",
                "title": "Building Bristle: A Bash Cleanup Utility",
                "status": "published",
            }
        ],
    }


def test_valid_manifest_is_accepted(
    valid_manifest: ManifestPayload,
) -> None:
    manifest = PostManifestRequest.model_validate(valid_manifest)

    assert_that(manifest.schema_version).is_equal_to(1)
    assert_that(manifest.release_number).is_equal_to(1)
    assert_that(manifest.manifest_version).is_equal_to(f"sha256:{'a' * 64}")
    assert_that(len(manifest.posts)).is_equal_to(1)


def test_unsupported_schema_version_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    valid_manifest["schemaVersion"] = 2

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_zero_release_number_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    valid_manifest["releaseNumber"] = 0

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_malformed_fingerprint_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    valid_manifest["manifestVersion"] = "sha256:invalid"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_invalid_post_uuid_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    valid_manifest["posts"][0]["id"] = "not-a-uuid"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_unsupported_post_status_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    valid_manifest["posts"][0]["status"] = "archived"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_unexpected_manifest_field_is_rejected(
    valid_manifest: ManifestPayload,
) -> None:
    invalid_manifest: dict[str, object] = {
        **valid_manifest,
        "unexpected": "value",
    }

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(invalid_manifest)
