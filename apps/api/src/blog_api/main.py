from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title="Abraham Bankole's Blog API",
        description="Backend API for my personal technical blog.",
        version="0.1.0",
    )

    return app
