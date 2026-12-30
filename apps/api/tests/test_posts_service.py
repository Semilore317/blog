from uuid import uuid4

import pytest
from assertpy import assert_that
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from blog_api.posts.models import Post
from blog_api.posts.service import PostService


def test_register_post_commits_post(db_session: Session) -> None:
    service = PostService(db_session)
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )

    result = service.register_post(post)

    assert_that(result).is_equal_to(post)
    assert_that(db_session.get(Post, post.id)).is_equal_to(post)


def test_register_post_rolls_back_on_integrity_error(db_session: Session) -> None:
    duplicate_post_id = uuid4()

    existing_post = Post(
        slug="existing-slug",
        title="Existing post",
        is_published=True,
    )

    db_session.add(existing_post)
    db_session.commit()

    duplicate_post = Post(
        id=duplicate_post_id,
        slug="existing-slug",
        title="Duplicate post",
        is_published=True,
    )

    service = PostService(db_session)

    with pytest.raises(IntegrityError):
        service.register_post(duplicate_post)

    assert_that(db_session.get(Post, duplicate_post_id)).is_none()
    assert_that(db_session.get(Post, existing_post.id)).is_equal_to(existing_post)


def test_get_post_returns_registered_post(db_session: Session) -> None:
    service = PostService(db_session)
    post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    service.register_post(post)

    result = service.get_post(post.id)

    assert_that(result).is_equal_to(post)


def test_get_post_returns_none_for_unknown_id(db_session: Session) -> None:
    service = PostService(db_session)

    result = service.get_post(uuid4())

    assert_that(result).is_none()


def test_list_posts_returns_registered_posts(db_session: Session) -> None:
    service = PostService(db_session)
    first_post = Post(
        slug="building-bristle",
        title="Building Bristle",
    )
    second_post = Post(
        slug="azure-storage-overflow",
        title="Azure Storage Overflow",
    )
    service.register_post(first_post)
    service.register_post(second_post)

    result = service.list_posts()

    assert_that(result).contains(first_post, second_post)
    assert_that(result).is_length(2)
