import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from blog_api.database.base import Base

if TYPE_CHECKING:
    from blog_api.auth.models.user import User


class UserSession(Base):
    """Represents a server-side authenticated browser session."""

    __tablename__ = "user_sessions"

    __table_args__ = (
        CheckConstraint(
            "expires_at > created_at",
            name="valid_expiry",
        ),
        CheckConstraint(
            "replaced_by_session_id IS NULL OR replaced_by_session_id != id",
            name="valid_replacement",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # SHA-256 hex digest of the opaque browser token.
    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # points to the replacement session after rotation.
    replaced_by_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="sessions",
    )
