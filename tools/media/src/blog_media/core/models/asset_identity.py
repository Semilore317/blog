import re
from dataclasses import dataclass
from pathlib import Path
from typing import Self
from uuid import UUID

from blog_media.core.services.asset_hasher import AssetHasher, ProcessingRecipe


@dataclass(frozen=True, slots=True)
class AssetIdentity:
    media_id: UUID
    version: str

    def __post_init__(self) -> None:
        if re.fullmatch(r"[0-9a-f]{64}", self.version) is None:
            raise ValueError("Asset version must be a lowercase SHA-256 digest")

    # decorator allows this:
    # so identity.prefix instead of identity.prefix()
    @property
    def prefix(self) -> str:
        return f"media/{self.media_id}/{self.version}"

    def object_key(self, relative_path: str) -> str:
        parts = relative_path.split("/")

        if any(part in ("", ".", "..") or "\\" in part or "\x00" in part for part in parts):
            raise ValueError("Invalid relative asset path")

        return f"{self.prefix}/{relative_path}"

    @classmethod
    def from_source(
        cls,
        media_id: UUID,
        source: Path,
        recipe: ProcessingRecipe,
    ) -> Self:
        source_hash = AssetHasher.hash_file(source)

        version = AssetHasher.asset_version(
            source_hash,
            recipe,
        )

        return cls(
            media_id=media_id,
            version=version,
        )
