from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

import typer

from blog_media.commands.image_commands import app as image_app
from blog_media.commands.preview_commands import app as preview_app
from blog_media.commands.publish_commands import publish
from blog_media.commands.video_commands import app as video_app
from blog_media.core.services.asset_hasher import AssetHasher

app = typer.Typer(
    name="blog-media",
    help="Media processing and publishing for the blog.",
    no_args_is_help=True,
    add_completion=False,
)

app.add_typer(image_app, name="image")
app.add_typer(video_app, name="video")
app.add_typer(preview_app, name="preview")

app.command(name="publish")(publish)


@app.callback()
def root() -> None:
    """Manage publication media."""


@app.command()
def version() -> None:
    """Display the installed CLI version."""
    typer.echo(package_version("blog-media"))


@app.command()
def hash(
    source: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            help="File whose SHA-256 digest should be calculated.",
        ),
    ],
) -> None:
    """Calculate the SHA-256 digest of a file."""
    typer.echo(AssetHasher.hash_file(source))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
