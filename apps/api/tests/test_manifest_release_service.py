from uuid import uuid4

import pytest
from assertpy import assert_that
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from blog_api.core.exceptions import ApplicationError
from blog_api.posts.application.release_service import ManifestReleaseService
from blog_api.posts.models import Post
from blog_api.posts.persistence.unit_of_work import (
    SqlAlchemyManifestReleaseUnitOfWork,
)
from blog_api.posts.releases import ManifestRelease
from blog_api.posts.schemas import PostManifestRequest


def make_manifest(
    release_number: int,
    posts: list[dict[str, str]],
    fingerprint: str = "a",
) -> PostManifestRequest:
    return PostManifestRequest.model_validate(
        {
            "schemaVersion": 1,
            "releaseNumber": release_number,
            "manifestVersion": f"sha256:{fingerprint * 64}",
            "posts": posts,
        }
    )


def make_post(
    post_id: str,
    slug: str,
    title: str,
    status: str = "published",
) -> dict[str, str]:
    return {
        "id": post_id,
        "slug": slug,
        "title": title,
        "status": status,
    }


def make_service(session: Session) -> ManifestReleaseService:
    return ManifestReleaseService(SqlAlchemyManifestReleaseUnitOfWork(session))


def test_apply_creates_posts_and_release(db_session: Session) -> None:
    post_id = uuid4()
    manifest = make_manifest(
        1,
        [make_post(str(post_id), "building-bristle", "Building Bristle")],
    )

    result = make_service(db_session).apply(manifest)

    post = db_session.get(Post, post_id)
    release = db_session.get(ManifestRelease, 1)

    assert post is not None
    assert release is not None

    assert_that(result.release_number).is_equal_to(1)
    assert_that(post.slug).is_equal_to("building-bristle")
    assert_that(post.is_published).is_true()
    assert_that(post.release_version).is_equal_to(1)
    assert_that(release.manifest_version).is_equal_to(manifest.manifest_version)


def test_apply_updates_posts_and_unpublishes_missing_posts(
    db_session: Session,
) -> None:
    retained_id = uuid4()
    removed_id = uuid4()
    service = make_service(db_session)

    service.apply(
        make_manifest(
            1,
            [
                make_post(str(retained_id), "old-slug", "Old title"),
                make_post(str(removed_id), "removed-post", "Removed post"),
            ],
        )
    )

    service.apply(
        make_manifest(
            2,
            [make_post(str(retained_id), "new-slug", "Updated title")],
            fingerprint="b",
        )
    )

    retained_post = db_session.get(Post, retained_id)
    removed_post = db_session.get(Post, removed_id)

    assert retained_post is not None
    assert removed_post is not None

    assert_that(retained_post.slug).is_equal_to("new-slug")
    assert_that(retained_post.title).is_equal_to("Updated title")
    assert_that(retained_post.is_published).is_true()
    assert_that(retained_post.release_version).is_equal_to(2)

    assert_that(removed_post.is_published).is_false()
    assert_that(removed_post.release_version).is_equal_to(2)


def test_same_release_and_fingerprint_is_idempotent(
    db_session: Session,
) -> None:
    post_id = uuid4()
    manifest = make_manifest(
        1,
        [make_post(str(post_id), "building-bristle", "Building Bristle")],
    )
    service = make_service(db_session)

    first_result = service.apply(manifest)
    second_result = service.apply(manifest)

    release = db_session.get(ManifestRelease, 1)

    assert release is not None

    assert_that(first_result.release_number).is_equal_to(second_result.release_number)
    post_count = db_session.scalar(select(func.count()).select_from(Post))

    assert_that(post_count).is_equal_to(1)
    assert_that(release.manifest_version).is_equal_to(manifest.manifest_version)


def test_same_release_with_different_fingerprint_is_rejected(
    db_session: Session,
) -> None:
    service = make_service(db_session)

    service.apply(make_manifest(1, [], fingerprint="a"))

    with pytest.raises(ApplicationError) as error:
        service.apply(make_manifest(1, [], fingerprint="b"))

    assert_that(error.value.code).is_equal_to("MANIFEST_RELEASE_CONFLICT")


def test_older_release_is_rejected(db_session: Session) -> None:
    service = make_service(db_session)

    service.apply(make_manifest(2, [], fingerprint="b"))

    with pytest.raises(ApplicationError) as error:
        service.apply(make_manifest(1, [], fingerprint="a"))

    assert_that(error.value.code).is_equal_to("MANIFEST_RELEASE_OUT_OF_ORDER")


def test_published_slugs_can_be_swapped_between_posts(
    db_session: Session,
) -> None:
    first_id = uuid4()
    second_id = uuid4()
    service = make_service(db_session)

    service.apply(
        make_manifest(
            1,
            [
                make_post(str(first_id), "first-post", "First post"),
                make_post(str(second_id), "second-post", "Second post"),
            ],
        )
    )

    service.apply(
        make_manifest(
            2,
            [
                make_post(str(first_id), "second-post", "First post"),
                make_post(str(second_id), "first-post", "Second post"),
            ],
            fingerprint="b",
        )
    )

    first_post = db_session.get(Post, first_id)
    second_post = db_session.get(Post, second_id)

    assert first_post is not None
    assert second_post is not None

    assert_that(first_post.slug).is_equal_to("second-post")
    assert_that(second_post.slug).is_equal_to("first-post")


def test_manifest_release_rolls_back_all_changes_on_failure(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    existing_id = uuid4()
    introduced_id = uuid4()
    service = make_service(db_session)

    service.apply(
        make_manifest(
            1,
            [make_post(str(existing_id), "original-slug", "Original title")],
        )
    )

    def fail_commit() -> None:
        raise RuntimeError("forced commit failure")

    monkeypatch.setattr(db_session, "commit", fail_commit)

    with pytest.raises(RuntimeError, match="forced commit failure"):
        service.apply(
            make_manifest(
                2,
                [
                    make_post(
                        str(existing_id),
                        "updated-slug",
                        "Updated title",
                    ),
                    make_post(
                        str(introduced_id),
                        "introduced-slug",
                        "Introduced title",
                    ),
                ],
                fingerprint="b",
            )
        )

    existing_post = db_session.get(Post, existing_id)

    assert existing_post is not None
    assert_that(existing_post.slug).is_equal_to("original-slug")
    assert_that(existing_post.title).is_equal_to("Original title")
    assert_that(existing_post.release_version).is_equal_to(1)
    assert_that(db_session.get(Post, introduced_id)).is_none()
    assert_that(db_session.get(ManifestRelease, 2)).is_none()


def test_retry_after_commit_with_lost_response_is_idempotent(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post_id = uuid4()
    manifest = make_manifest(
        1,
        [make_post(str(post_id), "building-bristle", "Building Bristle")],
    )
    service = make_service(db_session)

    real_commit = db_session.commit

    def commit_then_lose_response() -> None:
        real_commit()
        raise RuntimeError("response lost after commit")

    monkeypatch.setattr(db_session, "commit", commit_then_lose_response)

    with pytest.raises(RuntimeError, match="response lost after commit"):
        service.apply(manifest)

    # the database committed even though the caller received an error.
    assert db_session.get(Post, post_id) is not None
    assert db_session.get(ManifestRelease, 1) is not None

    # restore normal commit behavior and retry the exact same release.
    monkeypatch.setattr(db_session, "commit", real_commit)

    result = service.apply(manifest)

    assert_that(result.release_number).is_equal_to(1)
    assert_that(result.manifest_version).is_equal_to(manifest.manifest_version)

    post_count = db_session.scalar(select(func.count()).select_from(Post))
    release_count = db_session.scalar(select(func.count()).select_from(ManifestRelease))

    assert_that(post_count).is_equal_to(1)
    assert_that(release_count).is_equal_to(1)
