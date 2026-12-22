"""CLI interface for publishing staged media"""

from pathlib import Path
from typing import Annotated

import typer
from botocore.exceptions import BotoCoreError, ClientError

from blog_media.core.services.asset_staging import AssetStaging
from blog_media.manifests.services.manifest_asset_resolver import ManifestAssetResolver
from blog_media.manifests.services.manifest_store import ManifestStore
from blog_media.storage.config.r2_settings import R2Settings
from blog_media.storage.services.asset_publisher import AssetPublisher
from blog_media.storage.services.r2_client_factory import R2ClientFactory
from blog_media.storage.services.s3_storage import S3Storage


def publish(
    manifest_path: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=True,
            readable=True,
            help="Media manifest to publish",
        ),
    ],
    *,
    staging_root: Annotated[Path, typer.Option("--staging", help="Local asset staging directory.")],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Validate and display assets without uploading")
    ] = False,
) -> None:
    """Publish validated media to object storage"""
    try:
        manifest = ManifestStore.read(manifest_path)

        staging = AssetStaging(staging_root)

        resolver = ManifestAssetResolver(staging=staging)
        assets = resolver.resolve(manifest)
    except (ValueError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error

    total_size = sum(asset.size_bytes for asset in assets)

    typer.echo(f"Media ID:              {manifest.id}")
    typer.echo(f"Asset Version:         {manifest.asset_version}")
    typer.echo(f"Media type:            {manifest.type}")
    typer.echo(f"Assets:                {len(assets)}")
    typer.echo(f"Total size:            {total_size:,} bytes")
    typer.echo()

    if dry_run:
        typer.echo("Dry run: assets to publish")
        typer.echo()

        for asset in assets:
            typer.echo(f"{asset.object_key} ({asset.size_bytes:,}) bytes")

        typer.echo()
        typer.echo("Validation successful. No assets uploaded.")

        return

    try:
        settings = R2Settings.from_environment()

        client = R2ClientFactory.create(settings)

        storage = S3Storage(
            client=client,
            bucket_name=settings.bucket_name,
        )

        publisher = AssetPublisher(storage=storage)

        results = publisher.publish_all(assets)

    except (ValueError, OSError, RuntimeError, BotoCoreError, ClientError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error

    typer.echo("Publication results:")
    typer.echo()

    for object_key, status in results.items():
        typer.echo(f"{status.value.upper():<10} {object_key}")

    typer.echo()
    typer.echo(f"Sucessfully verified {len(results)} remote assets.")
