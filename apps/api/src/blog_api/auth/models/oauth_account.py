import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from blog_api.database.base import Base

if TYPE_CHECKING:
    from blog_api.auth.models.user import User


class OAuthAccount(Base):
    """Associates an external OAuth identity with an application user."""

    __tablename__ = "oauth_accounts"

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_subject",
            name="provider_subject",
        ),
        CheckConstraint(
            "provider IN ('google', 'github')",
            name="supported_provider",
        ),
        UniqueConstraint(
            "user_id",
            "provider",
            name="user_provider",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # the provider is the identity issuer
    provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    provider_subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # provider email claim, not the user's primary mail
    provider_email: Mapped[str | None] = mapped_column(
        String(320),
        nullable=True,
    )

    provider_email_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="oauth_accounts",
    )
