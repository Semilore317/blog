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
