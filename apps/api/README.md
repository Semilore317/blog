# Blog API

FastAPI backend for my personal blog publication and reader interactions.

## Development

The API uses Python 3.13 and `uv`.

Installs locked dependencies:

```bash
uv sync --locked --group dev
```

Run the API locally:

```bash
uv run uvicorn blog_api.main:create_app --factory --reload
```

Run tests:

```bash
uv run --locked pytest
```

Run quality checks:

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked lint-imports
```

## Configuration

Settings use the `BLOG_API_` environment prefix.

| Variable                   | Purpose                                          |
| -------------------------- | ------------------------------------------------ |
| `BLOG_API_DATABASE_URL`    | SQLAlchemy database URL                          |
| `BLOG_API_RELEASE_API_KEY` | Bearer credential for manifest release ingestion |
| `BLOG_API_LOG_LEVEL`       | Application log level                            |

The release endpoint must not be exposed without its credential configured.

## Database migrations

I'm using alembic for migrations

Check the current revision:

```bash
uv run --locked alembic current
```

Apply migrations:

```bash
uv run --locked alembic upgrade head
```

Check id the metadata differs from the migration history:

```bash
uv run --locked alembic check
```

Generate a migration after changing SQLAlchemy models:

```bash
uv run --locked alembic revision --autogenerate -m "describe the schema change"
```

### Current schema

The migration chain currently contains:

- `4689dcefb6a0`: initial posts table.
- `e557fa291115`: manifest release history.
- `c2b7a6e91d43`: durable comments.

## Manifest release ingestion

The publication registry is synced through:

```text
POST /posts/releases
```

The endpoint requires a Bearer credential configured through `BLOG_API_RELEASE_API_KEY`.

A release contains a monotonically increasing release number and a manifest fingerprint...no point over-engineering the number since it's quite basic.

### Retry behavior

Publication is transactional.

- If processing fails before commit, the transaction is rolled back.
- If the database commits but the response is lost, retry the exact same release.
- A retry with the same release number and fingerprint is idempotent.
- Reusing a release number with a different fingerprint is rejected.
- An older release number is rejected.
