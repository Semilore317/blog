import pytest
from authlib.integrations.starlette_client import OAuth
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from _test_client import create_test_client
from blog_api.core.exceptions import ResourceNotFoundError
from blog_api.main import create_app
from blog_api.posts.application.release_service import ManifestReleaseService


def test_create_app_uses_configured_metadata() -> None:
    app = create_app()

    assert app.title == "Abraham Bankole's Blog API"
    assert app.description == "Backend API for my personal blog."
    assert app.version == "0.1.0"


def test_lifespan_wires_manifest_release_service_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.main.create_database_engine",
        lambda: create_engine("sqlite://"),
    )
    app = create_app()

    with TestClient(app), app.state.manifest_release_service_provider() as service:
        assert isinstance(service, ManifestReleaseService)


def test_application_error_returns_consistent_response() -> None:
    app = create_app()

    @app.get("/test-error")
    def raise_not_found() -> None:
        raise ResourceNotFoundError("post")

    client = create_test_client(app)
    response = client.get("/test-error")

    # fmt: off
    assert response.status_code == 404
    assert response.json() == {
        "error":{
            "code": "RESOURCE_NOT_FOUND",
            "message": "The requested post was not found."
        }
    }
    # fmt: on


def test_lifespan_wires_application_sevices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "blog_api.main.create_database_engine",
        lambda: create_engine("sqlite://"),
    )

    app = create_app()

    with TestClient(app):
        with app.state.manifest_release_service_provider() as service:
            assert isinstance(service, ManifestReleaseService)

        assert isinstance(app.state.oauth, OAuth)
