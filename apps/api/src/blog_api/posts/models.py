import uuid

from sqlalchemy import Boolean, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from blog_api.database.base import TimestampedBase


class Post(TimestampedBase):
    """Represents a post in the publication register."""

    __tablename__ = "posts"

    # CREATE UNIQUE INDEX uq_posts_published_slug ON posts (slug) WHERE is_published = 1;
    # fmt:off
    __table_args__ = (
        Index(
            "uq_posts_published_slug",
            "slug",
            unique=True,
            sqlite_where=text("is_published = 1")
        ),
    )
    # fmt: on

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    release_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
