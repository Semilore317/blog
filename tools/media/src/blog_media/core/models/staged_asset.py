"""Metadata describing an immutable staged asset."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class StagedAsset:
    path: Path
    object_key: str
    content_type: str
    size_bytes: int
    checksum: str

    def __post_init__(self) -> None:
        if not self.object_key:
            raise ValueError("Object key cannot be empty")

        if not self.content_type:
            raise ValueError("Content type cannot be empty")

        if self.size_bytes <= 0:
            raise ValueError("Asset size must be positive")

        if re.fullmatch(r"[0-9a-f]{64}", self.checksum) is None:
            raise ValueError("Asset checksum must be a SHA-256 digest")
