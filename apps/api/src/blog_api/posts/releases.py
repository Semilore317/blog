from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from blog_api.database.base import TimestampedBase


class ManifestRelease(TimestampedBase):
    """Represents an accepted publication manifest release."""

    __tablename__ = "manifest_releases"

    release_number: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )
    manifest_version: Mapped[str] = mapped_column(
        String(71),
        nullable=False,
    )
