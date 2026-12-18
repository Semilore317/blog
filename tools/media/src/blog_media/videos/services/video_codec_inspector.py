"""Extract standardized codec identifiers from encoded MP4 files."""

from pathlib import Path

from blog_media.core.services.process_runner import ProcessRunner
from blog_media.videos.models.video_toolchain import VideoToolchain
from blog_media.videos.schemas.ffprobe_response import FFprobeResponse
from blog_media.videos.schemas.ffprobe_stream import FFprobeStream


class VideoCodecInspector:
    __slots__ = ("_toolchain",)

    def __init__(self, *, toolchain: VideoToolchain) -> None:
        self._toolchain = toolchain

    def inspect(self, source: Path) -> tuple[str, ...]:
        source = source.resolve(strict=True)

        if not source.is_file():
            raise ValueError("Source must be a regular file")

        execution = ProcessRunner.run(
            (
                str(self._toolchain.ffprobe.path),
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-show_streams",
                "-show_format",
                "-show_data",
                "-of",
                "json",
                str(source),
            ),
            timeout_seconds=30,
        )

        response = FFprobeResponse.model_validate_json(
            execution.stdout,
        )

        video = [stream for stream in response.streams if stream.codec_type == "video"]

        audio = [stream for stream in response.streams if stream.codec_type == "audio"]

        if len(video) != 1 or len(audio) > 1:
            raise ValueError("Unexpected encoded stream configuration")

        if len(response.streams) != len(video) + len(audio):
            raise ValueError("Unexpected encoded stream type")

        codecs = [self._video_codec(video[0])]

        if audio:
            codecs.append(self._audio_codec(audio[0]))

        return tuple(codecs)

    @staticmethod
    def _video_codec(stream: FFprobeStream) -> str:
        if stream.codec_name != "h264" or stream.codec_tag_string != "avc1":
            raise ValueError("Unsupported video codec")

        configuration = VideoCodecInspector._configuration_prefix(
            stream.extradata,
        )

        if len(configuration) < 4 or configuration[0] != 1:
            raise ValueError("Invalid AVC configuration record")

        return f"avc1.{configuration[1:4].hex()}"

    @staticmethod
    def _audio_codec(stream: FFprobeStream) -> str:
        if stream.codec_name != "aac" or stream.codec_tag_string != "mp4a":
            raise ValueError("Unsupported audio codec")

        configuration = VideoCodecInspector._configuration_prefix(
            stream.extradata,
        )

        if len(configuration) < 2:
            raise ValueError("Invalid AAC configuration record")

        audio_object_type = configuration[0] >> 3

        if audio_object_type != 2:
            raise ValueError("Expected AAC Low Complexity audio")

        return f"mp4a.40.{audio_object_type}"

    @staticmethod
    def _configuration_prefix(extradata: str | None) -> bytes:
        if extradata is None:
            raise ValueError("Missing codec configuration data")

        first_line = next(
            (line for line in extradata.splitlines() if line.startswith("00000000:")),
            None,
        )

        if first_line is None:
            raise ValueError("Invalid codec configuration hexdump")

        _, _, payload = first_line.partition(":")

        hexadecimal = payload.lstrip().split("  ", maxsplit=1)[0]

        return bytes.fromhex(hexadecimal)
