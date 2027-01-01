from fastapi import FastAPI

from _test_client import create_test_client
from blog_api.core.handlers import application_error_handler
from blog_api.posts.application.release_service import ManifestReleaseConflictError


def test_manifest_release_conflict_returns_409() -> None:
    app = FastAPI()
    app.add_exception_handler(
        ManifestReleaseConflictError,
        application_error_handler,
    )

    @app.get("/test")
    def raise_conflict() -> None:
        raise ManifestReleaseConflictError(
            code="MANIFEST_RELEASE_CONFLICT",
            message="This release number was already used with a different manifest.",
        )

    response = create_test_client(app).get("/test")

    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "MANIFEST_RELEASE_CONFLICT",
            "message": "This release number was already used with a different manifest.",
        }
    }
