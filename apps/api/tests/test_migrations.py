from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Connection, Engine, create_engine, inspect, text

API_ROOT = Path(__file__).resolve().parents[1]

INITIAL_REVISION = "4689dcefb6a0"
LATEST_REVISION = "c2b7a6e91d43"


def run_upgrade(engine: Engine, revision: str) -> None:
    with engine.connect() as connection:
        config = Config(str(API_ROOT / "alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def run_downgrade(engine: Engine, revision: str) -> None:
    with engine.connect() as connection:
        config = Config(str(API_ROOT / "alembic.ini"))
        config.attributes["connection"] = connection
        command.downgrade(config, revision)


def get_current_revision(connection: Connection) -> str | None:
    return MigrationContext.configure(connection).get_current_revision()


def test_fresh_database_upgrades_to_head(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")

    try:
        run_upgrade(engine, "head")

        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())

            assert "posts" in tables
            assert "manifest_releases" in tables
            assert "comments" in tables
            assert get_current_revision(connection) == LATEST_REVISION
    finally:
        engine.dispose()


def test_existing_database_upgrades_without_losing_posts(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")

    try:
        run_upgrade(engine, INITIAL_REVISION)

        post_id = "a" * 32
        timestamp = datetime.now(UTC).isoformat()

        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO posts (
                        id,
                        slug,
                        title,
                        is_published,
                        release_version,
                        created_at,
                        updated_at
                    )
                    VALUES (
                        :id,
                        :slug,
                        :title,
                        :is_published,
                        :release_version,
                        :created_at,
                        :updated_at
                    )
                    """
                ),
                {
                    "id": post_id,
                    "slug": "existing-post",
                    "title": "Existing post",
                    "is_published": True,
                    "release_version": 1,
                    "created_at": timestamp,
                    "updated_at": timestamp,
                },
            )

        run_upgrade(engine, "head")

        with engine.connect() as connection:
            post = (
                connection.execute(
                    text("SELECT id, slug, title FROM posts WHERE id = :id"),
                    {"id": post_id},
                )
                .mappings()
                .one()
            )

            tables = set(inspect(connection).get_table_names())

            assert post["id"] == post_id
            assert post["slug"] == "existing-post"
            assert post["title"] == "Existing post"
            assert "manifest_releases" in tables
            assert "comments" in tables
            assert get_current_revision(connection) == LATEST_REVISION
    finally:
        engine.dispose()


def test_database_can_be_downgraded_and_upgraded_again(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'rollback.db'}")

    try:
        run_upgrade(engine, "head")

        run_downgrade(engine, INITIAL_REVISION)

        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())

            assert "posts" in tables
            assert "manifest_releases" not in tables
            assert "comments" not in tables
            assert get_current_revision(connection) == INITIAL_REVISION

        run_downgrade(engine, "base")

        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())

            assert "posts" not in tables
            assert "manifest_releases" not in tables
            assert "comments" not in tables
            assert get_current_revision(connection) is None

        run_upgrade(engine, "head")

        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())

            assert "posts" in tables
            assert "manifest_releases" in tables
            assert "comments" in tables
            assert get_current_revision(connection) == LATEST_REVISION
    finally:
        engine.dispose()
