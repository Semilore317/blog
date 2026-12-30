from sqlalchemy import Engine, create_engine, event

from blog_api.core.config import get_settings


def create_database_engine() -> Engine:
    """Create the application's SQLAlchemy engine."""
    database_url = get_settings().database_url

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}

    engine = create_engine(
        database_url,
        connect_args=connect_args,
    )

    if database_url.startswith("sqlite"):
        configure_sqlite(engine)

    return engine


def configure_sqlite(engine: Engine) -> None:
    """Apply required SQLite settings to every new connection."""

    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(
        dbapi_connection: object,
        _connection_record: object,
    ) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]

        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA synchronous=FULL")
        cursor.execute("PRAGMA journal_mode=WAL")

        cursor.close()
