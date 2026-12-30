from collections.abc import Iterator
from typing import cast

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker


def get_db_session(request: Request) -> Iterator[Session]:
    """Provide a database session for the current request."""
    session_factory = cast(
        sessionmaker[Session],
        request.app.state.session_factory,
    )

    with session_factory() as session:
        yield session
