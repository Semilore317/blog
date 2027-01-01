import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from blog_api.database.base import Base

if TYPE_CHECKING:
    from blog_api.auth.models.oauth_account import OAuthAccount
    from blog_api.auth.models.user_session import UserSession


class User(Base):
    """Represents an application user."""

    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "(email is NULL AND normalized_email IS NULL)"
            "OR (email IS NOT NULL AND normalized_email IS NOT NULL)",
            name="email_normalization",
        ),
        CheckConstraint(
            "email_verified_at IS NULL OR email IS NOT NULL",
            name="verified_email_exists",
        ),
        CheckConstraint(
            "role IN ('reader', 'admin')",
            name="valid_role",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    # primary contact mail
    email: Mapped[str | None] = mapped_column(
        String(320),
        nullable=True,
    )

    # lowercase, whitespace-trimmed representation used for lookup and uniqueness
    normalized_email: Mapped[str | None] = mapped_column(
        String(320),
        unique=True,
        nullable=True,
    )

    # set only when the application has established that its primary mail is verified
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    role: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="reader",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    oauth_accounts: Mapped[list["OAuthAccount"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    sessions: Mapped[list["UserSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
