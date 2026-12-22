"""Publish immutable assets to remote object storage."""

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.core.services.asset_hasher import AssetHasher
from blog_media.storage.enums.upload_status import UploadStatus
from blog_media.storage.models.remote_object import RemoteObject
from blog_media.storage.services.s3_storage import S3Storage


class AssetPublisher:
    __slots__ = ("_storage",)

    def __init__(
        self,
        *,
        storage: S3Storage,
    ) -> None:
        self._storage = storage

    def publish(self, asset: StagedAsset) -> UploadStatus:
        remote = self._storage.head(asset.object_key)

        if remote is not None:
            self._validate_remote(
                asset=asset,
                remote=remote,
            )

            self._validate_local(asset)

            return UploadStatus.SKIPPED

        created = self._storage.put_if_absent(asset)

        # Verify the final remote state, even if another request
        # created the object before our conditional upload.
        remote = self._storage.head(asset.object_key)

        if remote is None:
            raise RuntimeError(f"Unable to verify remote asset: {asset.object_key}")

        self._validate_remote(
            asset=asset,
            remote=remote,
        )

        return UploadStatus.UPLOADED if created else UploadStatus.SKIPPED

    def publish_all(self, assets: tuple[StagedAsset, ...]) -> dict[str, UploadStatus]:
        keys = tuple(asset.object_key for asset in assets)

        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate assets keys in publication batch")

        ordered_assets = sorted(assets, key=self._publication_order)

        results: dict[str, UploadStatus] = {}

        for asset in ordered_assets:
            results[asset.object_key] = self.publish(asset)

        return results

    @staticmethod
    def _publication_order(asset: StagedAsset) -> tuple[int, str]:
        # publish HLS dependencies before the playlists that reference them
        if asset.object_key.endswith("/hls/master.m3u8"):  # the m3u8 file is the text playlist file
            priority = 2
        elif asset.object_key.endswith(".m3u8"):
            priority = 1
        else:
            priority = 0

        return priority, asset.object_key

    @staticmethod
    def _validate_local(asset: StagedAsset) -> None:
        if asset.path.stat().st_size != asset.size_bytes:
            raise ValueError("Staged asset size has changed")

        if AssetHasher.hash_file(asset.path) != asset.checksum:
            raise ValueError("Staged asset checksum has changed")

    @staticmethod
    def _validate_remote(
        *,
        asset: StagedAsset,
        remote: RemoteObject,
    ) -> None:
        mismatches: list[str] = []

        if remote.object_key != asset.object_key:
            mismatches.append("object key")

        if remote.size_bytes != asset.size_bytes:
            mismatches.append("size")

        if remote.checksum != asset.checksum:
            mismatches.append("checksum")

        if remote.content_type != asset.content_type:
            mismatches.append("content type")

        if remote.cache_control != S3Storage.IMMUTABLE_CACHE_CONTROL:
            mismatches.append("cache control")

        if mismatches:
            raise FileExistsError(
                f"Immutable asset conflict: {asset.object_key}; "
                f"mismatched fields: {', '.join(mismatches)}"
            )
