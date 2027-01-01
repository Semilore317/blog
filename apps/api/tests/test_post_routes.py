from typing import TypedDict

import pytest
from fastapi import FastAPI
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from _test_client import create_test_client
from blog_api.core.config import Settings
from blog_api.core.exceptions import ApplicationError
from blog_api.core.handlers import application_error_handler
from blog_api.posts.application.release_service import ManifestReleaseService
from blog_api.posts.dependencies import (
    get_manifest_release_service,
    require_release_api_key,
)
from blog_api.posts.persistence.unit_of_work import SqlAlchemyManifestReleaseUnitOfWork
from blog_api.posts.releases import ManifestRelease
from blog_api.posts.routes import router


class ManifestPostPayload(TypedDict):
    id: str
    slug: str
    title: str
    status: str


class ManifestPayload(TypedDict):
    schemaVersion: int
    releaseNumber: int
    manifestVersion: str
    posts: list[ManifestPostPayload]


def create_test_app(
    db_session: Session,
    *,
    authenticate: bool = True,
) -> FastAPI:
    app = FastAPI()
    app.include_router(router)
    app.add_exception_handler(
        ApplicationError,
        application_error_handler,
    )

    app.dependency_overrides[get_manifest_release_service] = lambda: ManifestReleaseService(
        SqlAlchemyManifestReleaseUnitOfWork(db_session)
    )

    if authenticate:
        app.dependency_overrides[require_release_api_key] = lambda: None

    return app


def test_apply_manifest_release_returns_camel_case_response(
    db_session: Session,
) -> None:
    client = create_test_client(create_test_app(db_session))

    response = client.post(
        "/posts/releases",
        json={
            "schemaVersion": 1,
            "releaseNumber": 1,
            "manifestVersion": "sha256:" + "a" * 64,
            "posts": [],
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "a" * 64,
    }


def test_apply_manifest_release_rejects_invalid_manifest(db_session: Session) -> None:
    client = create_test_client(create_test_app(db_session))

    response = client.post(
        "/posts/releases",
        json={
            "schemaVersion": 1,
            "releaseNumber": 0,
            "manifestVersion": "invalid",
            "posts": [],
        },
    )

    assert response.status_code == 422


def test_apply_manifest_release_rejects_missing_credentials(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: Settings(release_api_key=SecretStr("test-secret")),
    )

    client = create_test_client(create_test_app(db_session, authenticate=False))

    response = client.post(
        "/posts/releases",
        json={
            "schemaVersion": 1,
            "releaseNumber": 1,
            "manifestVersion": "sha256:" + "a" * 64,
            "posts": [],
        },
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_apply_manifest_release_accepts_valid_credentials(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: Settings(release_api_key=SecretStr("test-secret")),
    )

    client = create_test_client(create_test_app(db_session, authenticate=False))

    response = client.post(
        "/posts/releases",
        headers={"Authorization": "Bearer test-secret"},
        json={
            "schemaVersion": 1,
            "releaseNumber": 1,
            "manifestVersion": "sha256:" + "a" * 64,
            "posts": [],
        },
    )

    assert response.status_code == 200
    assert response.json()["releaseNumber"] == 1


def test_retry_after_success_returns_existing_release(
    db_session: Session,
) -> None:
    client = create_test_client(create_test_app(db_session))

    manifest: ManifestPayload = {
        "schemaVersion": 1,
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "a" * 64,
        "posts": [],
    }

    first_response = client.post("/posts/releases", json=manifest)
    retry_response = client.post("/posts/releases", json=manifest)

    assert first_response.status_code == 200
    assert retry_response.status_code == 200
    assert retry_response.json() == first_response.json()

    release_count = db_session.scalar(select(func.count()).select_from(ManifestRelease))

    assert release_count == 1


def test_same_release_with_different_fingerprint_returns_409(
    db_session: Session,
) -> None:
    client = create_test_client(create_test_app(db_session))

    manifest: ManifestPayload = {
        "schemaVersion": 1,
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "a" * 64,
        "posts": [],
    }

    first_reponse = client.post("/posts/releases", json=manifest)

    conflicting_manifest = {
        **manifest,
        "manifestVersion": "sha256:" + "b" * 64,
    }

    response = client.post("/posts/releases", json=conflicting_manifest)

    assert first_reponse.status_code == 200
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MANIFEST_RELEASE_CONFLICT"


def test_older_release_returns_409(
    db_session: Session,
) -> None:
    client = create_test_client(create_test_app(db_session))

    newer_manifest: ManifestPayload = {
        "schemaVersion": 1,
        "releaseNumber": 2,
        "manifestVersion": "sha256:" + "c" * 64,
        "posts": [],
    }
    older_manifest: ManifestPayload = {
        **newer_manifest,
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "d" * 64,
    }

    first_response = client.post("/posts/releases", json=newer_manifest)
    response = client.post("/posts/releases", json=older_manifest)

    assert first_response.status_code == 200
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MANIFEST_RELEASE_OUT_OF_ORDER"


def test_retry_after_lost_response_returns_existing_release(db_session: Session) -> None:
    client = create_test_client(create_test_app(db_session))

    manifest: ManifestPayload = {
        "schemaVersion": 1,
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "a" * 64,
        "posts": [],
    }

    # the server processes the request and commits the release
    first_response = client.post("/posts/releases", json=manifest)

    assert first_response.status_code == 200

    # simulate the client losing the response:
    # intentionally discard it and retry the same request.
    retry_response = client.post("/posts/releases", json=manifest)

    assert retry_response.status_code == 200
    assert retry_response.json() == {
        "releaseNumber": 1,
        "manifestVersion": "sha256:" + "a" * 64,
    }

    release_count = db_session.scalar(select(func.count()).select_from(ManifestRelease))

    assert release_count == 1
