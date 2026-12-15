"""Command-line interface for video operations."""

from pathlib import Path
from typing import Annotated

import typer

from blog_media.videos.models.audio_stream_info import AudioStreamInfo
from blog_media.videos.models.container_info import ContainerInfo
from blog_media.videos.models.video_stream_info import VideoStreamInfo
from blog_media.videos.services.video_environment import VideoEnvironment
from blog_media.videos.services.video_inspector import VideoInspector

app = typer.Typer(
    help="Inspect and process files.",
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
            help="Source media file to inspect",
        ),
    ],
) -> None:
    """Display container, video and audio stream information"""
    toolchain = VideoEnvironment.detect()
    inspector = VideoInspector(toolchain=toolchain)

    result = inspector.inspect(source)

    typer.echo(f"Source: {result.source}")
    typer.echo(f"Stream: {result.stream_count}")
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
