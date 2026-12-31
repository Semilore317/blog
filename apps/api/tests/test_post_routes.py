from collections.abc import Generator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from sqlalchemy.orm import Session

from blog_api.core.config import Settings
from blog_api.database.dependencies import get_db_session
from blog_api.posts.dependencies import require_release_api_key
from blog_api.posts.routes import router


def create_test_app(
    db_session: Session,
    *,
    authenticate: bool = True,
) -> FastAPI:
    app = FastAPI()
    app.include_router(router)

    def override_db_session() -> Generator[Session]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_db_session

    if authenticate:
        app.dependency_overrides[require_release_api_key] = lambda: None

    return app


def test_apply_manifest_release_returns_camel_case_response(
    db_session: Session,
) -> None:
    client = TestClient(create_test_app(db_session))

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
    client = TestClient(create_test_app(db_session))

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

    client = TestClient(create_test_app(db_session, authenticate=False))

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


def tests_apply_manifest_release_accepts_valid_credentials(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.posts.dependencies.get_settings",
        lambda: Settings(release_api_key=SecretStr("test-secret")),
    )

    client = TestClient(create_test_app(db_session, authenticate=False))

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
