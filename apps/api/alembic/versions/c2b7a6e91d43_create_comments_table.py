"""create comments table

Revision ID: c2b7a6e91d43
Revises: e557fa291115
Create Date: 2027-01-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c2b7a6e91d43"
down_revision: str | Sequence[str] | None = "e557fa291115"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create durable post discussions."""

    op.create_table(
        "comments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_comments")),
        sa.UniqueConstraint(
            "id",
            "post_id",
            name="uq_comments_id_post_id",
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_comments_post_id_posts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["parent_id", "post_id"],
            ["comments.id", "comments.post_id"],
            name="fk_comments_parent_post",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_comments_post_parent_created_id",
        "comments",
        ["post_id", "parent_id", "created_at", "id"],
    )


def downgrade() -> None:
    """Remove discussion persistence."""

    op.drop_index(
        "ix_comments_post_parent_created_id",
        table_name="comments",
    )
    op.drop_table("comments")
