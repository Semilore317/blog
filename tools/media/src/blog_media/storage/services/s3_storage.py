"""Operations against S3-compatible object storage"""

from __future__ import annotations

import base64
import hashlib
from typing import TYPE_CHECKING, ClassVar

from botocore.exceptions import ClientError

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.storage.models.remote_object import RemoteObject

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class S3Storage:
    __slots__ = (
        "_bucket_name",
        "_client",
    )

    CHUNK_SIZE: ClassVar[int] = 1024 * 1024

    IMMUTABLE_CACHE_CONTROL: ClassVar[str] = "public, max-age=31536000, immutable"

    def __init__(
        self,
        *,
        client: S3Client,
        bucket_name: str,
    ) -> None:
        if not bucket_name.strip():
            raise ValueError("Bucket name cannot be empty")

        self._client = client
        self._bucket_name = bucket_name

    def head(self, object_key: str) -> RemoteObject | None:
        """Retrieve the metadata of an object in storage without downloading content"""
        if not object_key:
            raise ValueError("Object key cannot be empty")

        try:
            response = self._client.head_object(
                Bucket=self._bucket_name,
                Key=object_key,
            )

        except ClientError as error:
            response_metadata = error.response.get("ResponseMetadata")

            if response_metadata is not None and response_metadata.get("HTTPStatusCode") == 404:
                return None

            raise

        size_bytes = response.get("ContentLength")

        if size_bytes < 0:
            raise RuntimeError("Invalid remote object size")

        metadata: dict[str, str] = response.get("Metadata", {})

        return RemoteObject(
            object_key=object_key,
            size_bytes=size_bytes,
            content_type=response.get("ContentType"),
            checksum=metadata.get("sha256"),
            cache_control=response.get("CacheControl"),
        )

    def put_if_absent(self, asset: StagedAsset) -> bool:
        with asset.path.open("rb") as source:
            sha256 = hashlib.sha256()  # identifies and verifies staged assets
            md5 = hashlib.md5(usedforsecurity=False)  # used for S3 transfer-integrity verification

            size_bytes = 0

            while chunk := source.read(self.CHUNK_SIZE):
                sha256.update(chunk)
                md5.update(chunk)

                size_bytes += len(chunk)

            if size_bytes != asset.size_bytes:
                raise ValueError("Staged asset size has changed")

            if sha256.hexdigest() != asset.checksum:
                raise ValueError("Staged asset checksum has changed")

            # s3 expects content-md5 as a base64-encoded binary digest
            content_md5 = base64.b64encode(md5.digest()).decode("ascii")

            # rewind the fle after hashing so the upload reads from the beginning.
            source.seek(0)

            try:
                self._client.put_object(
                    Bucket=self._bucket_name,
                    Key=asset.object_key,
                    Body=source,
                    ContentLength=asset.size_bytes,
                    ContentType=asset.content_type,
                    ContentMD5=content_md5,
                    CacheControl=self.IMMUTABLE_CACHE_CONTROL,
                    Metadata={
                        "sha256": asset.checksum,
                    },
                    IfNoneMatch="*",
                )

            except ClientError as error:
                response_metadata = error.response.get("ResponseMetadata")

                if response_metadata is not None and response_metadata.get("HTTPStatusCode") == 412:
                    return False

                raise

        return True
