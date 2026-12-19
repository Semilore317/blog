"""Validate author-supplied WebVTT caption files."""

import re
from decimal import Decimal
from pathlib import Path
from typing import ClassVar


class WebVTTValidator:
    MAX_FILES_BYTES: ClassVar[int] = 4 * 1024 * 1024

    TIMESTAMP_PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"(?:(?P<hours>[0-9]{2,}):)?"
        r"(?P<minutes>[0-5][0-9]):"
        r"(?P<seconds>[0-5][0-9])\."
        r"(?P<milliseconds>[0-9]{3})"
    )

    @classmethod
    def validate(
        cls,
        *,
        source: Path,
        duration_seconds: Decimal,
    ) -> bytes:
        if not duration_seconds.is_finite() or duration_seconds <= 0:
            raise ValueError("Invalid video duration")

        if not source.is_file():
            raise ValueError("Caption source must be a regular file")

        with source.open("rb") as file:
            content = file.read(cls.MAX_FILES_BYTES + 1)

        if len(content) > cls.MAX_FILES_BYTES:
            raise ValueError("Caption file exceeds size limit")

        text = content.decode("utf-8-sig")

        text = text.replace("\r\n", "\n").replace("\r", "\n")

        if "\x00" in text:
            raise ValueError("Caption file contains null characters")

        blocks = re.split(
            r"\n(?:[ \t]*\n)+",
            text.rstrip("\n"),
        )

        if not blocks or blocks[0] != "WEBVTT":
            raise ValueError("Missing or invalid WEBVTT header")

        cues = blocks[1:]

        if not cues:
            raise ValueError("Caption file contains no cues")

        previous_start = 0

        for index, cue in enumerate(cues, start=1):
            start, end = cls._validate_cue(cue)

            if start < previous_start:
                raise ValueError(f"Cue {index} is out of chronological order")

            if Decimal(end) / 1000 > duration_seconds:
                raise ValueError(f"Cue {index} exceeds video duration")

            previous_start = start

        return content

    @classmethod
    def _validate_cue(
        cls,
        cue: str,
    ) -> tuple[int, int]:
        lines = cue.split("\n")

        # the publishing pipeline accepts caption cues, not WebVTT comments,
        # styling blocks or custom regions
        first = lines[0]

        if first in ("NOTE", "STYLE", "REGION") or first.startswith(("NOTE", "NOTE\t")):
            raise ValueError("Unsupported WebVTT block")

        # a cue may begin with an optional identifier.
        timing_index = 0 if "-->" in first else 1

        if len(lines) <= timing_index + 1:
            raise ValueError("Incomplete WebVTT cue")

        timing = re.fullmatch(
            r"(\S+)[ \t]+-->[ \t]+(\S+)",
            lines[timing_index],
        )

        if timing is None:
            raise ValueError("Invalid cue timing")

        start = cls._parse_timestamp(timing.group(1))
        end = cls._parse_timestamp(timing.group(2))

        if end <= start:
            raise ValueError("Cue end must follow its start")

        payload = lines[timing_index + 1 :]

        if not any(line.strip() for line in payload):
            raise ValueError("Caption cur contains no text")

        if any("-->" in line for line in payload):
            raise ValueError("Unexpected timing information in cue text")

        return start, end

    @classmethod
    def _parse_timestamp(cls, timestamp: str) -> int:
        match = cls.TIMESTAMP_PATTERN.fullmatch(timestamp)

        if match is None:
            raise ValueError(f"Invalid WebVTT timestamp: {timestamp}")

        hours = int(match.group("hours") or "0")
        minutes = int(match.group("minutes"))
        seconds = int(match.group("seconds"))
        milliseconds = int(match.group("milliseconds"))

        return hours * 3_600_000 + minutes * 60_000 + seconds * 1_000 + milliseconds
