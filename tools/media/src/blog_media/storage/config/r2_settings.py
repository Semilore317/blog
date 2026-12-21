"""Configuration for Cloudflare R2 object storage"""

import os
import re
from dataclasses import dataclass
from typing import Self

from pydantic import SecretStr


@dataclass(frozen=True, slots=True, kw_only=True)
class R2Settings:
    account_id: str
    bucket_name: str

    access_key_id: SecretStr
    secret_access_key: SecretStr

    def __post_init__(self) -> None:
        if re.fullmatch(r"[0-9a-fA-F]{32}", self.account_id) is None:
            raise ValueError("Invalid Cloudflare account ID")

        if not self.bucket_name.strip():
            raise ValueError("Bucket name cannot be empty")

        if not self.access_key_id.get_secret_value():
            raise ValueError("Access key ID cannot be empty")

        if not self.secret_access_key.get_secret_value():
            raise ValueError("Secret access key cannot be empty")

    @property
    def endpoint_url(self) -> str:
        return f"https://{self.account_id}.r2.cloudflarestorage.com"

    @classmethod
    def from_environment(cls) -> Self:
        return cls(
            account_id=cls._require_environment("BLOG_R2_ACCOUNT_ID"),
            bucket_name=cls._require_environment("BLOG_R2_BUCKET_NAME"),
            access_key_id=SecretStr(cls._require_environment("BLOG_R2_ACCESS_KEY_ID")),
            secret_access_key=SecretStr(cls._require_environment("BLOG_R2_SECRET_ACCESS_KEY")),
        )

    @staticmethod
    def _require_environment(name: str) -> str:
        value = os.environ.get(name)

        if value is None or not value.strip():
            raise ValueError(f"Missing environment variable: {name}")

        return value
