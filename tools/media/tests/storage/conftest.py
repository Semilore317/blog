import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from botocore.stub import Stubber
from pydantic import SecretStr

from blog_media.core.models.staged_asset import StagedAsset
from blog_media.storage.config.r2_settings import R2Settings
from blog_media.storage.services.r2_client_factory import R2ClientFactory
from blog_media.storage.services.s3_storage import S3Storage


@pytest.fixture
def staged_asset(tmp_path: Path) -> StagedAsset:
    content = b"generated media asset"

    source = tmp_path / "480.webp"
    source.write_bytes(content)

    return StagedAsset(
        path=source,
        object_key="media/test/480.webp",
        content_type="image/webp",
        size_bytes=len(content),
        checksum=hashlib.sha256(content).hexdigest(),
    )


@pytest.fixture
def stubbed_storage() -> Iterator[tuple[S3Storage, Stubber]]:
    settings = R2Settings(
        account_id="a" * 32,
        bucket_name="blog-media-test",
        access_key_id=SecretStr("test-access-key"),
        secret_access_key=SecretStr("test-secret-key"),
    )

    client = R2ClientFactory.create(settings)

    storage = S3Storage(
        client=client,
        bucket_name=settings.bucket_name,
    )

    with Stubber(client) as stubber:
        yield storage, stubber

        stubber.assert_no_pending_responses()
