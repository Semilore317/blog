"""CLI for image operations"""

from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

import typer

from blog_media.core.services.asset_staging import AssetStaging
from blog_media.images.config.image_recipe import ImageRecipe
from blog_media.images.services.image_inspector import ImageInspector
from blog_media.images.services.image_processor import ImageProcessor
from blog_media.manifests.schemas.manifest_schema import EditorialMetadata
from blog_media.manifests.services.manifest_asset_resolver import ManifestAssetResolver
from blog_media.manifests.services.manifest_generator import ManifestGenerator
from blog_media.manifests.services.manifest_store import ManifestStore

app = typer.Typer(
    help="Inspect and process raster images.",
    no_args_is_help=True,
)


@app.command()
def inspect(
    source: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            help="Source image to inspect.",
        ),
    ],
) -> None:
    """Display information about a source image."""
    info = ImageInspector.inspect(source)

    typer.echo(f"Format:       {info.format}")
    typer.echo(f"Mode:         {info.mode}")
    typer.echo(f"Dimensions:   {info.width} x {info.height}")
    typer.echo(f"Frames:       {info.frame_count}")
    typer.echo(f"Pixels:       {info.pixel_count:,}")  # thousands separator
    typer.echo(f"Aspect ratio  {info.aspect_ratio:.4f}")
    typer.echo(f"Size:         {info.size_bytes:,} bytes")


@app.command()
def process(
    source: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            help="Original image to process.",
        ),
    ],
    *,
    staging_root: Annotated[
        Path,
        typer.Option(
            "--staging",
            help="Local asset staging directory",
        ),
    ],
    metadata_path: Annotated[
        Path,
        typer.Option(
            "--metadata",
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            help="Editorial metadata JSON file",
        ),
    ],
    manifest_path: Annotated[
        Path,
        typer.Option(
            "--manifest",
            file_okay=True,
            dir_okay=False,
            help="Destination for the generated media manifest.",
        ),
    ],
    media_id: Annotated[
        UUID | None,
        typer.Option(
            "--media-id",
            help="Existing media UUID.",
        ),
    ] = None,
) -> None:
    """Generate responsive image derivatives."""

    try:
        metadata = EditorialMetadata.model_validate_json(metadata_path.read_bytes())

        if manifest_path.suffix != ".json":
            raise ValueError("Manifest destination must be a JSON file")

    except (ValueError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error

    if media_id is None:
        media_id = uuid4()

    typer.echo(f"Media ID: {media_id}")

    staging = AssetStaging(staging_root)
    processor = ImageProcessor(staging=staging)

    result = processor.process(
        source=source,
        media_id=media_id,
        recipe=ImageRecipe(),
    )

    manifest = ManifestGenerator.from_image(result=result, metadata=metadata)

    resolver = ManifestAssetResolver(staging=staging)

    resolver.resolve(manifest)

    manifest_written = ManifestStore.write(manifest=manifest, destination=manifest_path)

    typer.echo(f"Asset version: {result.identity.version}")
    typer.echo(
        f"Source dimensions: {result.source_dimensions.width} x {result.source_dimensions.height}"
    )

    typer.echo()

    for derivative in result.derivatives:
        typer.echo(
            f"{derivative.format.value:<6} "
            f"{derivative.dimensions.width:>5} x "
            f"{derivative.dimensions.height:<5} "
            f"{derivative.size_bytes:>10,} bytes"
        )

    typer.echo()
    typer.echo(f"Generated {len(result.derivatives)} derivatives")
    typer.echo(f"Total size: {result.total_size_bytes:,} bytes")
    typer.echo(f"Staging root: {staging.root}")
    typer.echo(f"Manifest: {manifest_path.resolve()}")
    typer.echo(f"Manifest status: {'written' if manifest_written else 'unchanged'}")
