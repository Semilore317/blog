from uuid import uuid4

import pytest
from assertpy import assert_that
from pydantic import ValidationError

from blog_api.posts.schemas import PostManifestRequest


@pytest.fixture
def valid_manifest() -> dict[str, object]:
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
    valid_manifest: dict[str, object],
) -> None:
    manifest = PostManifestRequest.model_validate(valid_manifest)

    assert_that(manifest.schema_version).is_equal_to(1)
    assert_that(manifest.release_number).is_equal_to(1)
    assert_that(manifest.manifest_version).is_equal_to(f"sha256:{'a' * 64}")
    assert_that(len(manifest.posts)).is_equal_to(1)


def test_unsupported_schema_version_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    valid_manifest["schemaVersion"] = 2

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_zero_release_number_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    valid_manifest["releaseNumber"] = 0

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_malformed_fingerprint_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    valid_manifest["manifestVersion"] = "sha256:invalid"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_invalid_post_uuid_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    posts = valid_manifest["posts"]
    assert isinstance(posts, list)

    post = posts[0]
    assert isinstance(post, dict)
    post["id"] = "not-a-uuid"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_unsupported_post_status_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    posts = valid_manifest["posts"]
    assert isinstance(posts, list)

    post = posts[0]
    assert isinstance(post, dict)
    post["status"] = "archived"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)


def test_unexpected_manifest_field_is_rejected(
    valid_manifest: dict[str, object],
) -> None:
    valid_manifest["unexpected"] = "value"

    with pytest.raises(ValidationError):
        PostManifestRequest.model_validate(valid_manifest)
