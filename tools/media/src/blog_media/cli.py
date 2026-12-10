from importlib.metadata import version as package_version

import typer

app = typer.Typer(
    name="blog-media",
    help="Media processing and publishing for the blog.",
    no_args_is_help=True,
    add_completion=False,
)


@app.callback()
def root() -> None:
    """Manage publication media."""


@app.command()
def version() -> None:
    """Display the installed CLI version."""
    typer.echo(package_version("blog-media"))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
