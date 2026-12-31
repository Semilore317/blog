from pathlib import Path

from sqlalchemy import NullPool, create_engine, text

from blog_api.database.engine import configure_sqlite


def test_sqlite_pragmas_are_applied_to_new_connections(tmp_path: Path) -> None:
    database_path = tmp_path / "pragma-test.db"

    engine = create_engine(
        f"sqlite:///{database_path}",
        poolclass=NullPool,
    )

    configure_sqlite(engine)

    try:
        # open two separate connections to verify the settings aren't
        # limited to one connection
        for _ in range(2):
            with engine.connect() as connection:
                foreign_keys = connection.scalar(text("PRAGMA foreign_keys"))
                synchronous = connection.scalar(text("PRAGMA synchronous"))
                journal_mode = connection.scalar(text("PRAGMA journal_mode"))

                assert foreign_keys == 1
                assert synchronous == 2
                assert journal_mode == "wal"
    finally:
        engine.dispose()
