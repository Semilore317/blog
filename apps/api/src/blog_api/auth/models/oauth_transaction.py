import uuid
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from blog_api.database.base import Base


class OAuthTransaction(Base):
    """Stores short-lived state for an OAuth login or account-linking flow."""

    __tablename__ = "oauth_transactions"

    __table_args__ = (
        CheckConstraint(
            "provider IN ('google', 'github')",
            name="supported_provider",
        ),
        CheckConstraint(
            "purpose IN ('login', 'link')",
            name="valid_purpose",
        ),
        CheckConstraint(
            "(purpose = 'login' AND user_id IS NULL "
            "AND initiating_session_id IS NULL) "
            "OR (purpose = 'link' AND user_id IS NOT NULL "
            "AND initiating_session_id IS NOT NULL)",
            name="valid_transaction_context",
        ),
        CheckConstraint("expires_at > created_at", name="valid_expiry"),
        CheckConstraint(  # nonce --> number used once
            "(provider = 'google' AND nonce_hash IS NOT NULL)"
            "OR (provider = 'github' AND nonce_hash IS NULL)",
            name="valid_nonce",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    purpose: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
    )

    # Store hashes of the random state and OIDC nonce values.
    state_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    nonce_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    # Encrypted PKCE verifier. Encryption/decryption belongs to the application layer.
    code_verifier_ciphertext: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
    )

    # Populated only for account-linking transactions.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
    )

    initiating_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="CASCADE"),
        nullable=True,
    )

    # Must be validated as a safe local path before it is stored.
    return_path: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
        default="/",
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

    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
