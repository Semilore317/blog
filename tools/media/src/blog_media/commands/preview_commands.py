"""CLI commands for generating external link previews."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, cast

import httpx
import typer
import yaml
from pydantic import ValidationError

from blog_media.previews.services.youtube_preview_service import YouTubePreviewService

app = typer.Typer(
    help="Generate external link previews.",
    no_args_is_help=True,
)


@app.command()
def youtube(
    pin_path: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            writable=True,
            help="Youtube pin YAML file.",
        ),
    ],
) -> None:
    """Fetch Youtube metadata and update an existing pin."""

    try:
        loaded: object = yaml.safe_load(pin_path.read_text(encoding="utf-8"))

        if not isinstance(loaded, dict):
            raise ValueError("Invalid pin document")

        pin = cast("dict[str, object]", loaded)

        if pin.get("kind") != "embed":
            raise ValueError("Expected an embed pin")

        if pin.get("provider") != "youtube":
            raise ValueError("Expected a Youtube pin")

        url = pin.get("url")

        if not isinstance(url, str):
            raise ValueError("Pin must contain a YouTube URL")

        metadata = YouTubePreviewService.fetch(url)

        pin["preview"] = {
            "title": metadata.title,
            "authorName": metadata.author_name,
            "siteName": metadata.provider_name,
            "thumbnailUrl": metadata.thumbnail_url,
            "fetchedAt": datetime.now(UTC).date().isoformat(),
        }

        pin_path.write_text(
            yaml.safe_dump(
                pin,
                sort_keys=False,
                allow_unicode=True,
            ),
            encoding="utf-8",
        )

        typer.echo(f"Title:      {metadata.title}")
        typer.echo(f"Author:     {metadata.author_name}")
        typer.echo(f"Thumbnail:  {metadata.thumbnail_url}")
        typer.echo(f"\nUpdated:  {pin_path}")

    except (
        ValueError,
        ValidationError,
        httpx.HTTPError,
        yaml.YAMLError,
        OSError,
    ) as error:
        typer.echo(f"Preview generation failed: {error}", err=True)
        raise typer.Exit(code=1) from error
