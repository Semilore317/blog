import uuid

from sqlalchemy import (
    Boolean,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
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


class Comment(TimestampedBase):
    """A durable discussion comment belonging to a post."""

    __tablename__ = "comments"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "post_id",
            name="uq_comments_id_post_id",
        ),
        ForeignKeyConstraint(
            ["parent_id", "post_id"],
            ["comments.id", "comments.post_id"],
            name="fk_comments_parent_post",
            ondelete="RESTRICT",
        ),
        Index(
            "ix_comments_post_parent_created_id",
            "post_id",
            "parent_id",
            "created_at",
            "id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="RESTRICT"),  # prevent destroying thread structure
        nullable=False,
    )

    parent_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)

    body: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
