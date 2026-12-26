from dataclasses import replace
from typing import cast
from unittest.mock import Mock, call

import pytest
from assertpy import assert_that

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.storage.enums.upload_status import UploadStatus
from blog_media.storage.models.remote_object import RemoteObject
from blog_media.storage.services.asset_publisher import AssetPublisher
from blog_media.storage.services.s3_storage import S3Storage


@pytest.fixture
def storage_mock() -> Mock:
    return Mock(spec=S3Storage)


@pytest.fixture
def publisher(storage_mock: Mock) -> AssetPublisher:
    return AssetPublisher(
        storage=cast(S3Storage, storage_mock),
    )


def remote_for(asset: StagedAsset) -> RemoteObject:
    return RemoteObject(
        object_key=asset.object_key,
        size_bytes=asset.size_bytes,
        content_type=asset.content_type,
        checksum=asset.checksum,
        cache_control=S3Storage.IMMUTABLE_CACHE_CONTROL,
    )


def test_publisher_uploads_new_asset(
    publisher: AssetPublisher,
    storage_mock: Mock,
    staged_asset: StagedAsset,
) -> None:
    storage_mock.head.side_effect = [
        None,
        remote_for(staged_asset),
    ]

    storage_mock.put_if_absent.return_value = True

    result = publisher.publish(staged_asset)

    assert_that(result).is_equal_to(UploadStatus.UPLOADED)

    storage_mock.put_if_absent.assert_called_once_with(staged_asset)

    assert_that(storage_mock.head.call_count).is_equal_to(2)  # type: ignore


def test_publisher_skips_identical_remote_asset(
    publisher: AssetPublisher,
    storage_mock: Mock,
    staged_asset: StagedAsset,
) -> None:
    storage_mock.head.return_value = remote_for(staged_asset)

    result = publisher.publish(staged_asset)

    assert_that(result).is_equal_to(UploadStatus.SKIPPED)

    storage_mock.put_if_absent.assert_not_called()


def test_publisher_rejects_conflicting_remote_asset(
    publisher: AssetPublisher,
    storage_mock: Mock,
    staged_asset: StagedAsset,
) -> None:
    remote = replace(
        remote_for(staged_asset),
        checksum="0" * 64,
    )

    storage_mock.head.return_value = remote

    with pytest.raises(
        FileExistsError,
        match="Immutable asset conflict",
    ):
        publisher.publish(staged_asset)

    storage_mock.put_if_absent.assert_not_called()


def test_publisher_handles_conditional_upload_race(
    publisher: AssetPublisher,
    storage_mock: Mock,
    staged_asset: StagedAsset,
) -> None:
    storage_mock.head.side_effect = [
        None,
        remote_for(staged_asset),
    ]

    storage_mock.put_if_absent.return_value = False

    result = publisher.publish(staged_asset)

    assert_that(result).is_equal_to(UploadStatus.SKIPPED)

    storage_mock.put_if_absent.assert_called_once_with(staged_asset)

    assert_that(storage_mock.head.call_count).is_equal_to(2)  # type: ignore


def test_publisher_uploads_hls_dependencies_before_playlists(
    publisher: AssetPublisher,
    storage_mock: Mock,
    staged_asset: StagedAsset,
) -> None:
    master = replace(
        staged_asset,
        object_key="media/test/hls/master.m3u8",
        content_type="application/vnd.apple.mpegurl",
    )

    playlist = replace(
        staged_asset,
        object_key="media/test/hls/480p/index.m3u8",
        content_type="application/vnd.apple.mpegurl",
    )

    segment = replace(
        staged_asset,
        object_key="media/test/hls/480p/segment.m4s",
        content_type="video/iso.segment",
    )

    assets = (master, playlist, segment)

    remote_objects = {asset.object_key: remote_for(asset) for asset in assets}

    storage_mock.head.side_effect = remote_objects.__getitem__

    results = publisher.publish_all(assets)

    assert_that(list(results)).is_equal_to(
        [
            segment.object_key,
            playlist.object_key,
            master.object_key,
        ]
    )

    assert_that(storage_mock.head.call_args_list).is_equal_to(  # type: ignore
        [
            call(segment.object_key),
            call(playlist.object_key),
            call(master.object_key),
        ]
    )
