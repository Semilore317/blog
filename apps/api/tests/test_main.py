from fastapi.testclient import TestClient

from blog_api.core.exceptions import ResourceNotFoundError
from blog_api.main import create_app


def test_create_app_uses_configured_metadata() -> None:
    app = create_app()

    assert app.title == "Abraham Bankole's Blog API"
    assert app.description == "Backend API for my personal blog."
    assert app.version == "0.1.0"


def test_application_error_returns_consistent_response() -> None:
    app = create_app()

    @app.get("/test-error")
    def raise_not_found() -> None:
        raise ResourceNotFoundError("post")

    client = TestClient(app)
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
