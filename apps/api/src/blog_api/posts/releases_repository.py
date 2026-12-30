from sqlalchemy import select
from sqlalchemy.orm import Session

from blog_api.posts.releases import ManifestRelease


class ManifestReleaseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_number(self, release_number: int) -> ManifestRelease | None:
        return self.session.get(ManifestRelease, release_number)

    def get_latest(self) -> ManifestRelease | None:
        statement = select(ManifestRelease).order_by(ManifestRelease.release_number.desc()).limit(1)
        return self.session.scalars(statement).first()

    def add(self, release: ManifestRelease) -> None:
        self.session.add(release)
