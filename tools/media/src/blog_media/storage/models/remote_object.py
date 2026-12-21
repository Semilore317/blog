"""Metadata describing an existing object in remote storage"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class RemoteObject:
    object_key: str
    size_bytes: int
    content_type: str | None
    checksum: str | None
    cache_control: str | None
