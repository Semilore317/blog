from uuid import uuid4

from assertpy import assert_that
from sqlalchemy.orm import Session

from blog_api.posts.models import Post
from blog_api.posts.repository import PostRepository


def test_add_post(db_session: Session) -> None:
    repository = PostRepository(db_session)
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )

    repository.add(post)

    assert_that(db_session.new).contains(post)


def test_get_by_id_returns_post(db_session: Session) -> None:
    repository = PostRepository(db_session)
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    repository.add(post)
    db_session.flush()

    result = repository.get_by_id(post.id)

    assert_that(result).is_equal_to(post)


def test_get_by_id_returns_none_for_unknown_id(db_session: Session) -> None:
    repository = PostRepository(db_session)

    result = repository.get_by_id(uuid4())

    assert_that(result).is_none()


def test_list_all_returns_registered_posts(db_session: Session) -> None:
    repository = PostRepository(db_session)
    first_post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    second_post = Post(
        slug="azure-storage-overflow",
        title="Azure Storage Overflow",
    )

    repository.add(first_post)
    repository.add(second_post)
    db_session.flush()

    result = repository.list_all()

    assert_that(result).contains(first_post, second_post)
    assert_that(result).is_length(2)


def test_repository_does_not_commit_transaction(db_session: Session) -> None:
    repository = PostRepository(db_session)
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    repository.add(post)
    db_session.flush()

    db_session.rollback()

    result = db_session.get(Post, post.id)

    assert_that(result).is_none()
