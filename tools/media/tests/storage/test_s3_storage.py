import base64
import hashlib

import pytest
from assertpy import assert_that
from botocore.exceptions import ClientError
from botocore.stub import ANY, Stubber

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.storage.services.s3_storage import S3Storage


def test_head_returns_remote_object(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
) -> None:
    storage, stubber = stubbed_storage

    stubber.add_response(
        "head_object",
        {
            "ContentLength": staged_asset.size_bytes,
            "ContentType": staged_asset.content_type,
            "CacheControl": S3Storage.IMMUTABLE_CACHE_CONTROL,
            "Metadata": {
                "sha256": staged_asset.checksum,
            },
        },
        {
            "Bucket": "blog-media-test",
            "Key": staged_asset.object_key,
        },
    )

    result = storage.head(staged_asset.object_key)

    assert result is not None

    assert_that(result.object_key).is_equal_to(staged_asset.object_key)
    assert_that(result.size_bytes).is_equal_to(staged_asset.size_bytes)
    assert_that(result.checksum).is_equal_to(staged_asset.checksum)
    assert_that(result.content_type).is_equal_to(staged_asset.content_type)


def test_head_returns_none_for_missing_object(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
) -> None:
    storage, stubber = stubbed_storage

    stubber.add_client_error(
        "head_object",
        service_error_code="NotFound",
        http_status_code=404,
        expected_params={
            "Bucket": "blog-media-test",
            "Key": staged_asset.object_key,
        },
    )

    result = storage.head(staged_asset.object_key)

    assert_that(result).is_none()


def test_head_propagates_permission_error(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
) -> None:
    storage, stubber = stubbed_storage

    stubber.add_client_error(
        "head_object",
        service_error_code="AccessDenied",
        http_status_code=403,
        expected_params={
            "Bucket": "blog-media-test",
            "Key": staged_asset.object_key,
        },
    )

    with pytest.raises(ClientError):
        storage.head(staged_asset.object_key)


@pytest.fixture
def upload_params(
    staged_asset: StagedAsset,
) -> dict[str, object]:
    content_md5 = base64.b64encode(
        hashlib.md5(
            staged_asset.path.read_bytes(),
            usedforsecurity=False,
        ).digest()
    ).decode("ascii")

    return {
        "Bucket": "blog-media-test",
        "Key": staged_asset.object_key,
        "Body": ANY,
        "ContentLength": staged_asset.size_bytes,
        "ContentType": staged_asset.content_type,
        "ContentMD5": content_md5,
        "CacheControl": S3Storage.IMMUTABLE_CACHE_CONTROL,
        "Metadata": {
            "sha256": staged_asset.checksum,
        },
        "IfNoneMatch": "*",
    }


def test_put_if_absent_uploads_missing_object(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
    upload_params: dict[str, object],
) -> None:
    storage, stubber = stubbed_storage

    stubber.add_response("put_object", {}, upload_params)

    result = storage.put_if_absent(staged_asset)

    assert_that(result).is_true()


def test_put_if_absent_rejects_existing_object(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
    upload_params: dict[str, object],
) -> None:
    storage, stubber = stubbed_storage

    stubber.add_client_error(
        "put_object",
        service_error_code="PreconditionFailed",
        http_status_code=412,
        expected_params=upload_params,
    )

    result = storage.put_if_absent(staged_asset)

    assert_that(result).is_false()


def test_put_if_absent_rejects_changed_file_size(
    stubbed_storage: tuple[S3Storage, Stubber],
    staged_asset: StagedAsset,
) -> None:
    storage, _ = stubbed_storage

    staged_asset.path.write_bytes(b"changed")

    with pytest.raises(ValueError, match="Staged asset size has changed"):
        storage.put_if_absent(staged_asset)


def test_put_if_absent_rejects_changed_checksum(
    stubbed_storage: tuple[S3Storage, Stubber], staged_asset: StagedAsset
) -> None:
    storage, _ = stubbed_storage

    content = bytearray(staged_asset.path.read_bytes())
    content[0] ^= 0xFF

    staged_asset.path.write_bytes(content)

    with pytest.raises(ValueError, match="Staged asset checksum has changed"):
        storage.put_if_absent(staged_asset)
