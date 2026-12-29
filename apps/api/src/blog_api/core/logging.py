import logging

from blog_api.core.config import Settings

APP_LOGGER_NAME = "blog_api"


def configure_logging(settings: Settings) -> None:
    """Configure application logging."""
    logger = logging.getLogger(APP_LOGGER_NAME)
    logger.setLevel(settings.log_level.value)
