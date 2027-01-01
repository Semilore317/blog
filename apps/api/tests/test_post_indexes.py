from sqlalchemy import text
from sqlalchemy.orm import Session


def test_published_slug_lookup_uses_partial_index(
    db_session: Session,
) -> None:
    query_plan = db_session.execute(
        text(
            """
            EXPLAIN QUERY PLAN
            SELECT *
            FROM posts
            WHERE slug = :slug
              AND is_published = 1
            """
        ),
        {"slug": "example-post"},
    ).all()

    plan_details = " ".join(row[3] for row in query_plan)

    assert "uq_posts_published_slug" in plan_details


def test_comment_thread_lookup_uses_composite_index(db_session: Session) -> None:
    query_plan = db_session.execute(
        text(
            """
                EXPLAIN QUERY PLAN
                select id
                FROM comments
                WHERE post_id = :post_id
                    AND parent_id IS NULL
                ORDER BY created_at, id
                """
        ),
        {"post_id": "00000000-0000-0000-0000-000000000001"},
    ).all()

    plan_details = " ".join(row[3] for row in query_plan)

    assert "ix_comments_post_parent_created_id" in plan_details
