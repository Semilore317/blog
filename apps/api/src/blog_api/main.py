from fastapi import FastAPI

from blog_api.api import api_router
from blog_api.core.config import get_settings
from blog_api.core.exceptions import ApplicationError
from blog_api.core.handlers import application_error_handler


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
    )

    # fmt: off
    app.add_exception_handler(
        ApplicationError,
        application_error_handler,
    )
    # fmt: on

    app.include_router(api_router)

    return app
