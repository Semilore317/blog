from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class ReleaseRecord:
    release_number: int
    manifest_version: str


class ManifestReleaseRepository(Protocol):
    def get_by_number(self, release_number: int) -> ReleaseRecord | None: ...
    def get_latest(self) -> ReleaseRecord | None: ...
    def add(
        self,
        release_number: int,
        manifest_version: str,
    ) -> ReleaseRecord: ...


class PostRepository(Protocol):
    def unpublish_all(self, release_version: int) -> Sequence[UUID]: ...
    def add(
        self,
        post_id: UUID,
        *,
        slug: str,
        title: str,
        is_published: bool,
        release_version: int,
    ) -> None: ...
    def update(
        self,
        post_id: UUID,
        *,
        slug: str,
        title: str,
        is_published: bool,
        release_version: int,
    ) -> None: ...


class ManifestReleaseUnitOfWork(Protocol):
    @property
    def posts(self) -> PostRepository: ...

    @property
    def releases(self) -> ManifestReleaseRepository: ...

    def flush(self) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
