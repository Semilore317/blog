"""Convert FFprobe responses into internal media models."""

from pathlib import Path

from blog_media.videos.models.audio_stream_info import AudioStreamInfo
from blog_media.videos.models.container_info import ContainerInfo
from blog_media.videos.models.media_probe_result import MediaProbeResult
from blog_media.videos.models.video_stream_info import VideoStreamInfo
from blog_media.videos.parsers.ffprobe_value_parser import FFprobeValueParser
from blog_media.videos.schemas.ffprobe_format import FFprobeFormat
from blog_media.videos.schemas.ffprobe_response import FFprobeResponse
from blog_media.videos.schemas.ffprobe_stream import FFprobeStream


class MediaProbeParser:
    @staticmethod
    def parse(
        raw_output: bytes,
        *,
        source: Path,
    ) -> MediaProbeResult:
        response = FFprobeResponse.model_validate_json(raw_output)

        video_streams: list[VideoStreamInfo] = []
        audio_streams: list[AudioStreamInfo] = []
        other_stream_count = 0
        indices: set[int] = set()

        for stream in response.streams:
            if stream.index < 0:
                raise ValueError("Stream index cannot be negative")

            if stream.index in indices:
                raise ValueError(f"Duplicate stream index: {stream.index}")

            indices.add(stream.index)

            match stream.codec_type:
                case "video":
                    video_streams.append(MediaProbeParser._parse_video(stream))

                case "audio":
                    audio_streams.append(MediaProbeParser._parse_audio(stream))

                case _:
                    other_stream_count += 1

        return MediaProbeResult(
            source=source,
            container=MediaProbeParser._parse_container(
                response.format,
                source=source,
            ),
            video_streams=tuple(video_streams),
            audio_streams=tuple(audio_streams),
            other_stream_count=other_stream_count,
        )

    @staticmethod
    def _parse_container(
        container: FFprobeFormat,
        *,
        source: Path,
    ) -> ContainerInfo:
        size_bytes = FFprobeValueParser.optional_integer(container.size)

        if size_bytes is None:
            size_bytes = source.stat().st_size

        format_names = tuple(name.strip() for name in container.format_name.split(","))

        if not all(format_names):
            raise ValueError("Invalid container format names")

        return ContainerInfo(
            format_names=format_names,
            duration_seconds=FFprobeValueParser.optional_decimal(container.duration),
            start_time_seconds=FFprobeValueParser.optional_decimal(container.start_time),
            size_bytes=size_bytes,
            bit_rate=FFprobeValueParser.optional_integer(container.bit_rate),
        )

    @staticmethod
    def _parse_video(stream: FFprobeStream) -> VideoStreamInfo:
        if stream.width is None or stream.height is None:
            raise ValueError(f"Missing dimensions for video stream {stream.index}")

        average_frame_rate = FFprobeValueParser.optional_fraction(stream.avg_frame_rate)
        base_frame_rate = FFprobeValueParser.optional_fraction(stream.r_frame_rate)
        sample_aspect_ratio = FFprobeValueParser.optional_fraction(stream.sample_aspect_ratio)

        return VideoStreamInfo(
            index=stream.index,
            codec_name=stream.codec_name,
            time_base=FFprobeValueParser.optional_fraction(stream.time_base),
            duration_ts=stream.duration_ts,
            duration_seconds=FFprobeValueParser.optional_decimal(stream.duration),
            bit_rate=FFprobeValueParser.optional_integer(stream.bit_rate),
            is_default=stream.disposition.default == 1,
            width=stream.width,
            height=stream.height,
            pixel_format=stream.pix_fmt,
            average_frame_rate=(None if average_frame_rate == 0 else average_frame_rate),
            base_frame_rate=(None if base_frame_rate == 0 else base_frame_rate),
            sample_aspect_ratio=(None if sample_aspect_ratio == 0 else sample_aspect_ratio),
            frame_count=FFprobeValueParser.optional_integer(stream.nb_frames),
            rotation_degrees=MediaProbeParser._parse_rotation(stream),
            is_attached_picture=stream.disposition.attached_pic == 1,
        )

    @staticmethod
    def _parse_rotation(
        stream: FFprobeStream,
    ) -> int:
        rotation: int | None = None

        for side_data in stream.side_data_list:
            if side_data.side_data_type != "Display Matrix":
                continue

            if side_data.rotation is None:
                raise ValueError("Display matrix is missing rotation information")

            candidate = side_data.rotation % 360

            if rotation is not None and rotation != candidate:
                raise ValueError(f"Conflicting rotations in stream {stream.index}")

            rotation = candidate

        return rotation if rotation is not None else 0

    @staticmethod
    def _parse_audio(stream: FFprobeStream) -> AudioStreamInfo:
        return AudioStreamInfo(
            index=stream.index,
            codec_name=stream.codec_name,
            time_base=FFprobeValueParser.optional_fraction(stream.time_base),
            duration_ts=stream.duration_ts,
            duration_seconds=FFprobeValueParser.optional_decimal(stream.duration),
            bit_rate=FFprobeValueParser.optional_integer(stream.bit_rate),
            is_default=stream.disposition.default == 1,
            sample_rate=FFprobeValueParser.optional_integer(stream.sample_rate),
            channels=stream.channels,
            channel_layout=stream.channel_layout,
        )
