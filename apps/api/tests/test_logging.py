import logging

import pytest

from blog_api.core.config import LogLevel, Settings
from blog_api.core.logging import configure_logging


def test_configure_logging_sets_level() -> None:
    settings = Settings(log_level=LogLevel.DEBUG)

    configure_logging(settings)

    logger = logging.getLogger("blog_api")

    assert logger.level == logging.DEBUG


def test_startup_message_is_info(caplog: pytest.LogCaptureFixture) -> None:
    from blog_api.main import create_app

    with caplog.at_level(logging.INFO, logger="blog_api"):
        create_app()

    records = [record for record in caplog.records if record.name == "blog_api.main"]

    assert len(records) == 1
    assert records[0].levelno == logging.INFO
    assert "Starting application" in records[0].message
