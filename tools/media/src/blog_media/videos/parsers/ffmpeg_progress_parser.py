"""Incrementally decode FFmpeg progress reports."""

from decimal import Decimal
from typing import ClassVar

from blog_media.videos.enums.encoding_status import EncodingStatus
from blog_media.videos.models.encoding_progress import EncodingProgress
from blog_media.videos.parsers.ffprobe_value_parser import FFprobeValueParser


class FFmpegProgressParser:
    MAX_LINE_BYTES: ClassVar[int] = 4096
    MAX_REPORT_FIELDS: ClassVar[int] = 128

    def __init__(self) -> None:
        self._buffer = bytearray()
        self._fields: dict[str, str] = {}
        self._ended = False

    def feed(
        self,
        chunk: bytes,
    ) -> tuple[EncodingProgress, ...]:
        if not chunk:
            return ()

        if self._ended:
            raise ValueError("Received data after final progress report")

        self._buffer.extend(chunk)

        reports: list[EncodingProgress] = []

        while True:
            newline = self._buffer.find(b"\n")

            if newline == -1:
                break

            if newline > self.MAX_LINE_BYTES:
                raise ValueError("Progress line exceeds maximum size")

            line = bytes(self._buffer[:newline])
            del self._buffer[: newline + 1]

            report = self._consume_line(line)

            if report is not None:
                reports.append(report)

        if len(self._buffer) > self.MAX_LINE_BYTES:
            raise ValueError("Progress line exceeds maximum size")

        return tuple(reports)

    def finish(self) -> None:
        if self._buffer or self._fields:
            raise ValueError("Incomplete FFmpeg progress report")

        if not self._ended:
            raise ValueError("Missing final FFmpeg progress report")

    def _consume_line(self, raw_line: bytes) -> EncodingProgress | None:
        line = raw_line.decode("utf-8").strip()

        if not line:
            return None

        if self._ended:
            raise ValueError("Received data after final progress report")

        # line = "speed=2.5x"
        # key = "speed", separator = "=",value = "2.5x"
        key, separator, value = line.partition("=")

        if not separator or not key:
            raise ValueError(f"Malformed progress line: {line!r}")

        if key in self._fields:
            raise ValueError(f"Duplicate progress field: {key}")

        if len(self._fields) >= self.MAX_REPORT_FIELDS:
            raise ValueError("Too many progress fields")

        self._fields[key] = value.strip()

        if key != "progress":
            return None

        report = self._build_report()

        self._fields.clear()
        self._ended = report.is_final

        return report

    def _build_report(self) -> EncodingProgress:
        fields = self._fields

        timestamp_us = FFprobeValueParser.optional_integer(fields.get("out_time_us"))

        output_time: Decimal | None = None

        if timestamp_us is not None:
            output_time = Decimal(timestamp_us) / Decimal(1_000_000)

        return EncodingProgress(
            status=EncodingStatus(fields["progress"]),
            frame_count=FFprobeValueParser.optional_integer(fields.get("frame")),
            processing_fps=FFprobeValueParser.optional_decimal(fields.get("fps")),
            output_time_seconds=output_time,
            speed=self._parse_speed(fields.get("speed")),
            total_size_bytes=FFprobeValueParser.optional_integer(fields.get("total_size")),
            duplicated_frames=FFprobeValueParser.optional_integer(fields.get("dup_frames")),
            dropped_frames=FFprobeValueParser.optional_integer(fields.get("drop_frames")),
        )

    @staticmethod
    def _parse_speed(value: str | None) -> Decimal | None:
        if value is None or value == "N/A":
            return None

        if not value.endswith("x"):
            raise ValueError(f"Invalid encoding speed: {value!r}")

        return FFprobeValueParser.optional_decimal(value.removesuffix("x").strip())
