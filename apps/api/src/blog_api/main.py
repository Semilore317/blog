import logging
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager

from fastapi import FastAPI

from blog_api.api import api_router
from blog_api.auth.oauth import create_oauth_registry
from blog_api.core.config import get_settings
from blog_api.core.exceptions import ApplicationError
from blog_api.core.handlers import application_error_handler
from blog_api.core.logging import configure_logging
from blog_api.database.engine import create_database_engine
from blog_api.database.session import create_session_factory
from blog_api.posts.application.release_service import ManifestReleaseService
from blog_api.posts.persistence.unit_of_work import SqlAlchemyManifestReleaseUnitOfWork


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
    oauth = create_oauth_registry(get_settings())
    app.state.oauth = oauth

    engine = create_database_engine()

    try:
        app.state.engine = engine

        session_factory = create_session_factory(engine)
        app.state.session_factory = session_factory

        @contextmanager
        def manifest_release_service_provider() -> Generator[ManifestReleaseService]:
            with session_factory() as session:
                yield ManifestReleaseService(SqlAlchemyManifestReleaseUnitOfWork(session))

        app.state.manifest_release_service_provider = manifest_release_service_provider

        yield
    finally:
        engine.dispose()
