import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from blog_api.api import api_router
from blog_api.core.config import get_settings
from blog_api.core.exceptions import ApplicationError
from blog_api.core.handlers import application_error_handler
from blog_api.core.logging import configure_logging
from blog_api.database.engine import create_database_engine
from blog_api.database.session import create_session_factory


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    logger = logging.getLogger(__name__)
    configure_logging(settings)
    logger.info(
        "Starting application in %s environment",
        settings.environment,
    )

    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        lifespan=lifespan,
    )

    @app.get("/")
    def home() -> dict[str, str]:
        return {"message": "Hello"}

    # fmt: off
    app.add_exception_handler(
        ApplicationError,
        application_error_handler,
    )
    # fmt: on

    app.include_router(api_router)

    return app


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application resource."""
    engine = create_database_engine()
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)

    try:
        yield
    finally:
        engine.dispose()
