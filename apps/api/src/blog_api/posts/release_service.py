from sqlalchemy.orm import Session

from blog_api.core.exceptions import ApplicationError
from blog_api.posts.models import Post
from blog_api.posts.releases import ManifestRelease
from blog_api.posts.releases_repository import ManifestReleaseRepository
from blog_api.posts.repository import PostRepository
from blog_api.posts.schemas import PostManifestRequest


class ManifestReleaseConflictError(ApplicationError):
    """Raised when a manifest release conflicts with the release history."""

    def __init__(self, *, code: str, message: str) -> None:
        super().__init__(code=code, message=message)


class ManifestReleaseService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.posts = PostRepository(session)
        self.releases = ManifestReleaseRepository(session)

    def apply(self, manifest: PostManifestRequest) -> ManifestRelease:
        try:
            existing_release = self.releases.get_by_number(manifest.release_number)

            if existing_release is not None:
                if existing_release.manifest_version == manifest.manifest_version:
                    self.session.commit()
                    self.session.refresh(existing_release)
                    return existing_release

                raise ManifestReleaseConflictError(
                    code="MANIFEST_RELEASE_CONFLICT",
                    message="This release number was already used with a different manifest.",
                )

            latest_release = self.releases.get_latest()

            if (
                latest_release is not None
                and manifest.release_number < latest_release.release_number
            ):
                raise ManifestReleaseConflictError(
                    code="MANIFEST_RELEASE_OUT_OF_ORDER",
                    message="The manifest release is older than the latest accepted release.",
                )

            existing_posts = {post.id: post for post in self.posts.list_all()}

            # Unpublish existing posts first so published-slug swaps do not
            # temporarily violate the partial unique index.
            for post in existing_posts.values():
                post.is_published = False
                post.release_version = manifest.release_number

            self.session.flush()

            for entry in manifest.posts:
                post = existing_posts.get(entry.id)

                if post is None:
                    post = Post(id=entry.id)
                    self.posts.add(post)

                post.slug = entry.slug
                post.title = entry.title
                post.is_published = entry.status == "published"
                post.release_version = manifest.release_number

            release = ManifestRelease(
                release_number=manifest.release_number,
                manifest_version=manifest.manifest_version,
            )
            self.releases.add(release)

            self.session.commit()
            self.session.refresh(release)

        except Exception:
            self.session.rollback()
            raise

        return release
