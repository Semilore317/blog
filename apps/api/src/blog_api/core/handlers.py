from fastapi import Request
from fastapi.responses import JSONResponse

from blog_api.core.exceptions import ApplicationError, ResourceNotFoundError
from blog_api.posts.application.release_service import ManifestReleaseConflictError

APPLICATION_ERROR_STATUS_CODES: dict[type[ApplicationError], int] = {
    ResourceNotFoundError: 404,
    ManifestReleaseConflictError: 409,
}


async def application_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Convert application errors into consistent HTTP responses."""
    assert isinstance(exc, ApplicationError)

    return JSONResponse(
        status_code=APPLICATION_ERROR_STATUS_CODES[type(exc)],
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        },
    )
