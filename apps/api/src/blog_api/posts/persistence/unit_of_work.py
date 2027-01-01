from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from blog_api.posts.application.ports import ReleaseRecord
from blog_api.posts.models import Post
from blog_api.posts.releases import ManifestRelease


class SqlAlchemyPostRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def unpublish_all(self, release_version: int) -> list[UUID]:
        posts = list(self.session.scalars(select(Post)).all())
        for post in posts:
            post.is_published = False
            post.release_version = release_version
        return [post.id for post in posts]

    def add(
        self,
        post_id: UUID,
        *,
        slug: str,
        title: str,
        is_published: bool,
        release_version: int,
    ) -> None:
        self.session.add(
            Post(
                id=post_id,
                slug=slug,
                title=title,
                is_published=is_published,
                release_version=release_version,
            )
        )

    def update(
        self,
        post_id: UUID,
        *,
        slug: str,
        title: str,
        is_published: bool,
        release_version: int,
    ) -> None:
        post = self.session.get(Post, post_id)
        if post is None:
            raise LookupError(f"Post {post_id} no longer exists.")
        post.slug = slug
        post.title = title
        post.is_published = is_published
        post.release_version = release_version


class SqlAlchemyManifestReleaseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_number(self, release_number: int) -> ReleaseRecord | None:
        release = self.session.get(ManifestRelease, release_number)
        if release is None:
            return None
        return ReleaseRecord(release.release_number, release.manifest_version)

    def get_latest(self) -> ReleaseRecord | None:
        statement = select(ManifestRelease).order_by(ManifestRelease.release_number.desc()).limit(1)
        release = self.session.scalars(statement).first()
        if release is None:
            return None
        return ReleaseRecord(release.release_number, release.manifest_version)

    def add(
        self,
        release_number: int,
        manifest_version: str,
    ) -> ReleaseRecord:
        release = ManifestRelease(
            release_number=release_number,
            manifest_version=manifest_version,
        )
        self.session.add(release)
        return ReleaseRecord(release.release_number, release.manifest_version)


class SqlAlchemyManifestReleaseUnitOfWork:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.posts = SqlAlchemyPostRepository(session)
        self.releases = SqlAlchemyManifestReleaseRepository(session)

    def flush(self) -> None:
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
