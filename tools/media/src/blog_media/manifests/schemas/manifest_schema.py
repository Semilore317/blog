"""Shared validation policy and fields for media manifests."""

import re
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

type NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]

type SHA256Digest = Annotated[
    str,
    StringConstraints(
        pattern=r"^[0-9a-f]{64}$",
    ),
]

type PositiveInteger = Annotated[
    int,
    Field(gt=0),
]


class ManifestSchema(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        frozen=True,
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
    )


class ManifestDimensions(ManifestSchema):
    width: PositiveInteger
    height: PositiveInteger


class EditorialMetadata(ManifestSchema):
    source: NonEmptyString

    alternative_text: NonEmptyString
    caption: NonEmptyString | None = None

    attribution: NonEmptyString | None = None
    rights: NonEmptyString

    capture_date: date | None = None
    public_location: NonEmptyString | None = None
    gallery_visible: bool = False


class MediaManifestBase(EditorialMetadata):
    id: UUID
    version: Literal[1] = 1
    asset_version: SHA256Digest

    dimensions: ManifestDimensions

    def validate_asset_path(self, path: str) -> None:
        prefix = f"media/{self.id}/{self.asset_version}/"

        if not path.startswith(prefix):
            raise ValueError("Asset path does not belong to this media version")

        relative_path = path[len(prefix) :]

        for part in relative_path.split("/"):
            if re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part) is None:
                raise ValueError(f"Invalid asset path: {path}")
