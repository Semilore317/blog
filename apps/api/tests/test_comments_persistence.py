from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from blog_api.posts.models import Comment, Post
from blog_api.posts.persistence.unit_of_work import SqlAlchemyPostRepository


def test_unpublishing_post_preserves_comments(db_session: Session) -> None:
    post = Post(
        slug="azure-storage-overflow",
        title="Azure Storage Overflow",
        is_published=True,
    )
    db_session.add(post)
    db_session.flush()

    comment = Comment(
        post_id=post.id,
        body="This was an interesting discovery.",
    )
    db_session.add(comment)
    db_session.flush()

    repository = SqlAlchemyPostRepository(db_session)
    repository.unpublish_all(post.release_version)
    db_session.flush()

    persisted_comment = db_session.get(Comment, comment.id)

    assert persisted_comment is not None
    assert persisted_comment.body == comment.body
    assert post.is_published is False


def test_comment_can_reply_to_comment_on_same_post(
    db_session: Session,
) -> None:
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    db_session.add(post)
    db_session.flush()

    parent = Comment(
        post_id=post.id,
        body="Original comment",
    )
    db_session.add(parent)
    db_session.flush()

    reply = Comment(
        post_id=post.id,
        parent_id=parent.id,
        body="A reply",
    )
    db_session.add(reply)
    db_session.flush()

    assert db_session.get(Comment, reply.id) is not None


def test_comment_cannot_reply_across_posts(db_session: Session) -> None:
    first_post = Post(
        slug="first-post",
        title="First post",
    )
    second_post = Post(
        slug="second-post",
        title="Second post",
    )
    db_session.add_all([first_post, second_post])
    db_session.flush()

    parent = Comment(
        post_id=first_post.id,
        body="Comment on the first post",
    )
    db_session.add(parent)
    db_session.flush()

    invalid_reply = Comment(
        post_id=second_post.id,
        parent_id=parent.id,
        body="This must be rejected",
    )
    db_session.add(invalid_reply)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_comment_cannot_reference_unknown_post(db_session: Session) -> None:
    comment = Comment(
        post_id=uuid4(),
        body="This post does not exist",
    )
    db_session.add(comment)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_post_cannot_be_deleted_while_comments_exist(
    db_session: Session,
) -> None:
    post = Post(
        slug="persistent-discussion",
        title="Persistent discussion",
    )
    db_session.add(post)
    db_session.flush()

    db_session.add(
        Comment(
            post_id=post.id,
            body="Keep this discussion intact.",
        )
    )
    db_session.flush()

    db_session.delete(post)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()
