from blog_api.core.exceptions import ApplicationError
from blog_api.posts.application.ports import ManifestReleaseUnitOfWork, ReleaseRecord
from blog_api.posts.schemas import PostManifestRequest


class ManifestReleaseConflictError(ApplicationError):
    """Raised when a manifest release conflicts with the release history."""

    def __init__(self, *, code: str, message: str) -> None:
        super().__init__(code=code, message=message)


class ManifestReleaseService:
    def __init__(self, unit_of_work: ManifestReleaseUnitOfWork) -> None:
        self.unit_of_work = unit_of_work

    def apply(self, manifest: PostManifestRequest) -> ReleaseRecord:
        try:
            existing_release = self.unit_of_work.releases.get_by_number(manifest.release_number)

            if existing_release is not None:
                if existing_release.manifest_version == manifest.manifest_version:
                    self.unit_of_work.commit()
                    return existing_release

                raise ManifestReleaseConflictError(
                    code="MANIFEST_RELEASE_CONFLICT",
                    message="This release number was already used with a different manifest.",
                )

            latest_release = self.unit_of_work.releases.get_latest()

            if (
                latest_release is not None
                and manifest.release_number < latest_release.release_number
            ):
                raise ManifestReleaseConflictError(
                    code="MANIFEST_RELEASE_OUT_OF_ORDER",
                    message="The manifest release is older than the latest accepted release.",
                )

            existing_post_ids = set(self.unit_of_work.posts.unpublish_all(manifest.release_number))

            self.unit_of_work.flush()

            for entry in manifest.posts:
                update = (
                    self.unit_of_work.posts.update
                    if entry.id in existing_post_ids
                    else (self.unit_of_work.posts.add)
                )
                update(
                    entry.id,
                    slug=entry.slug,
                    title=entry.title,
                    is_published=entry.status == "published",
                    release_version=manifest.release_number,
                )

            release = self.unit_of_work.releases.add(
                manifest.release_number,
                manifest.manifest_version,
            )

            self.unit_of_work.commit()
        except Exception:
            self.unit_of_work.rollback()
            raise

        return release
