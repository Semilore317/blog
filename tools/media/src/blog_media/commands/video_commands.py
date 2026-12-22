"""Command-line interface for video operations."""

from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

import typer

from blog_media.commands.video_progress import (
    VideoProcessingProgress,
    VideoProgressReporter,
)
from blog_media.core.services.asset_staging import AssetStaging
from blog_media.manifests.schemas.manifest_schema import EditorialMetadata
from blog_media.manifests.services.manifest_asset_resolver import (
    ManifestAssetResolver,
)
from blog_media.manifests.services.manifest_generator import ManifestGenerator
from blog_media.manifests.services.manifest_store import ManifestStore
from blog_media.videos.config.video_recipe import VideoRecipe
from blog_media.videos.models.audio_stream_info import AudioStreamInfo
from blog_media.videos.models.caption_track import CaptionTrack
from blog_media.videos.models.container_info import ContainerInfo
from blog_media.videos.models.video_captions import VideoCaptions
from blog_media.videos.models.video_processing_result import VideoProcessingResult
from blog_media.videos.models.video_stream_info import VideoStreamInfo
from blog_media.videos.services.video_environment import VideoEnvironment
from blog_media.videos.services.video_inspector import VideoInspector
from blog_media.videos.services.video_processor import VideoProcessor

app = typer.Typer(
    help="Inspect and process video files.",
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
            help="Source media file to inspect.",
        ),
    ],
) -> None:
    """Display container, video and audio stream information."""

    toolchain = VideoEnvironment.detect()

    inspector = VideoInspector(toolchain=toolchain)

    result = inspector.inspect(source)

    typer.echo(f"Source: {result.source}")
    typer.echo(f"Streams: {result.stream_count}")
    typer.echo()

    _display_container(result.container)

    for stream in result.video_streams:
        typer.echo()
        _display_video(stream)

    for stream in result.audio_streams:
        typer.echo()
        _display_audio(stream)

    if result.other_stream_count:
        typer.echo()
        typer.echo(f"Other streams: {result.other_stream_count}")


@app.command()
def process(
    source: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            help="Original video to process.",
        ),
    ],
    *,
    staging_root: Annotated[
        Path,
        typer.Option(
            "--staging",
            help="Local asset staging directory.",
        ),
    ],
    speech: Annotated[
        str,
        typer.Option(
            "--speech",
            help="Whether the video contains speech: yes or no.",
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
            help="Editorial metadata JSON file.",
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
    caption_specs: Annotated[
        list[str] | None,
        typer.Option(
            "--caption",
            help="Caption language, label and path separated by colons. Repeatable.",
        ),
    ] = None,
    poster_timestamp_ms: Annotated[
        int,
        typer.Option(
            "--poster-timestamp-ms",
            help="Poster extraction timestamp in milliseconds.",
        ),
    ] = 0,
    adaptive_threshold_seconds: Annotated[
        int,
        typer.Option(
            "--adaptive-threshold",
            help="Minimum duration in seconds for adaptive HLS delivery.",
        ),
    ] = 60,
    timeout_seconds: Annotated[
        int,
        typer.Option(
            "--timeout",
            help="Maximum execution time in seconds per encoding operation.",
        ),
    ] = 3600,
) -> None:
    """Generate video playback assets, posters and captions."""
    if speech not in ("yes", "no"):
        typer.echo("--speech must be either yes or no.", err=True)
        raise typer.Exit(code=2)

    if timeout_seconds <= 0:
        typer.echo("--timeout must be positive.", err=True)
        raise typer.Exit(code=2)

    try:
        metadata = EditorialMetadata.model_validate_json(metadata_path.read_bytes())

        if manifest_path.suffix != ".json":
            raise ValueError("Manifest destination must be a JSON file")

        captions = VideoCaptions(
            contains_speech=speech == "yes",
            tracks=_parse_caption_tracks(caption_specs or []),
        )

        recipe = VideoRecipe(
            poster_timestamp_ms=poster_timestamp_ms,
            adaptive_threshold_seconds=adaptive_threshold_seconds,
        )

    except (ValueError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error

    media_id = media_id if media_id is not None else uuid4()

    typer.echo(f"Media ID: {media_id}")

    staging = AssetStaging(staging_root)

    processor = VideoProcessor(
        staging=staging,
        toolchain=VideoEnvironment.detect(),
    )

    with VideoProgressReporter.create_display() as display:
        progress = VideoProcessingProgress(display=display)

        result = processor.process(
            source=source,
            media_id=media_id,
            recipe=recipe,
            captions=captions,
            timeout_seconds=timeout_seconds,
            on_plan=progress.prepare,
            on_progress=progress.update,
        )

    manifest = ManifestGenerator.from_video(
        result=result,
        metadata=metadata,
    )

    resolver = ManifestAssetResolver(staging=staging)
    resolver.resolve(manifest)

    manifest_written = ManifestStore.write(
        manifest=manifest,
        destination=manifest_path,
    )

    _display_processing_result(result)

    typer.echo(f"Staging root: {staging.root}")
    typer.echo(f"Manifest: {manifest_path.resolve()}")
    typer.echo(f"Manifest status: {'written' if manifest_written else 'unchanged'}")


def _parse_caption_tracks(
    specifications: list[str],
) -> tuple[CaptionTrack, ...]:
    tracks: list[CaptionTrack] = []

    for index, specification in enumerate(specifications):
        parts = specification.split(":", maxsplit=2)

        if len(parts) != 3:
            raise ValueError("Caption specification must use LANGUAGE:LABEL:PATH")

        language, label, filename = parts

        if not all(part.strip() for part in parts):
            raise ValueError("Caption fields cannot be empty")

        source = Path(filename).resolve(strict=True)

        if not source.is_file():
            raise ValueError(f"Caption source is not a file: {source}")

        tracks.append(
            CaptionTrack(
                source=source,
                language=language.strip(),
                label=label.strip(),
                is_default=index == 0,
            )
        )

    return tuple(tracks)


def _display_processing_result(
    result: VideoProcessingResult,
) -> None:
    typer.echo()

    typer.echo(f"Asset version: {result.identity.version}")
    typer.echo(f"Delivery:      {result.plan.delivery.value}")
    typer.echo(f"Duration:      {result.plan.duration_seconds:.3f} seconds")

    typer.echo(f"Dimensions:    {result.dimensions.width} x {result.dimensions.height}")

    typer.echo()
    typer.echo("Generated assets:")

    for asset in result.assets:
        relative_path = asset.object_key.removeprefix(f"{result.identity.prefix}/")

        typer.echo(f"  {relative_path:<45}{asset.size_bytes:>12,} bytes")

    typer.echo()
    typer.echo(f"Generated {len(result.assets)} assets")
    typer.echo(f"Total size: {result.total_size_bytes:,} bytes")


def _display_container(container: ContainerInfo) -> None:
    typer.echo("Container")

    typer.echo(f"  Formats:  {', '.join(container.format_names)}")
    typer.echo(f"  Size:     {container.size_bytes:,} bytes")

    if container.duration_seconds is not None:
        typer.echo(f"  Duration: {container.duration_seconds:.3f} s")

    if container.bit_rate is not None:
        typer.echo(f"  Bitrate:  {container.bit_rate:,} bit/s")


def _display_video(stream: VideoStreamInfo) -> None:
    typer.echo(f"Video stream #{stream.index}")

    typer.echo(f"  Codec:        {stream.codec_name or 'Unknown'}")
    typer.echo(f"  Dimensions:   {stream.width} x {stream.height}")
    typer.echo(f"  Pixel format: {stream.pixel_format or 'Unknown'}")
    typer.echo(f"  Rotation:     {stream.rotation_degrees} degrees")
    typer.echo(f"  Default:      {stream.is_default}")
    typer.echo(f"  Attached pic: {stream.is_attached_picture}")

    if stream.average_frame_rate is not None:
        typer.echo(
            f"  Frame rate:   "
            f"{float(stream.average_frame_rate):.3f} fps "
            f"({stream.average_frame_rate})"
        )

    if stream.display_aspect_ratio is not None:
        ratio = stream.display_aspect_ratio

        typer.echo(f"  Aspect ratio: {ratio.numerator}:{ratio.denominator}")

    if stream.frame_count is not None:
        typer.echo(f"  Frames:       {stream.frame_count:,}")


def _display_audio(stream: AudioStreamInfo) -> None:
    typer.echo(f"Audio stream #{stream.index}")

    typer.echo(f"  Codec:   {stream.codec_name or 'Unknown'}")
    typer.echo(f"  Layout:  {stream.channel_layout or 'Unknown'}")
    typer.echo(f"  Default: {stream.is_default}")

    if stream.sample_rate is not None:
        typer.echo(f"  Sample rate: {stream.sample_rate:,} Hz")

    if stream.channels is not None:
        typer.echo(f"  Channels:    {stream.channels}")
