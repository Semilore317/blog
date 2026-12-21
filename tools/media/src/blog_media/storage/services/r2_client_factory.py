"""Construct an authenticated S3 client for Cloudflare R2."""

# postpone annotation evaluation so type-only imports
# do not need to exist at runtime
from __future__ import annotations

from typing import TYPE_CHECKING

from boto3.session import Session
from botocore.config import Config

from blog_media.storage.config.r2_settings import R2Settings

# S3Client is provided by development-only type stubs.
# import it for static analysis without requiring it at runtime
if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class R2ClientFactory:
    @staticmethod
    def create(settings: R2Settings) -> S3Client:
        config = Config(
            signature_version="s3v4",
            connect_timeout=15,
            read_timeout=120,
            retries={
                "mode": "standard",
                "total_max_attempts": 5,
            },
            s3={
                "addressing_style": "path",
            },
            request_checksum_calculation="when_required",
        )

        # unrelated AWS service overloads lack installed type stubs.
        return Session().client(  # pyright: ignore[reportUnknownMemberType]
            service_name="s3",
            endpoint_url=settings.endpoint_url,
            region_name="auto",
            aws_access_key_id=settings.access_key_id.get_secret_value(),
            aws_secret_access_key=settings.secret_access_key.get_secret_value(),
            config=config,
        )
