import re
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PostManifestEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    slug: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    status: Literal["draft", "published"]


class PostManifestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = Field(alias="schemaVersion")
    # ~ 9 quadrillion MAX_SAFE_INT
    release_number: int = Field(alias="releaseNumber", ge=1, le=2**53 - 1)
    manifest_version: str = Field(alias="manifestVersion")
    posts: list[PostManifestEntry]

    @field_validator("manifest_version")
    @classmethod
    def validate_manifest_version(cls, value: str) -> str:
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", value):
            raise ValueError("Manifest version must be a SHA-256 fingerprint")

        return value
