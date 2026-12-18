"""Measured properties of a generated HLS media playlist."""

from dataclasses import dataclass
from decimal import Decimal
from math import ceil
from pathlib import Path

from blog_media.videos.models.hls_segment import HLSSegment


@dataclass(frozen=True, slots=True, kw_only=True)
class HLSMediaPlaylist:
    path: Path
    initialization_path: Path
    target_duration_seconds: int
    segments: tuple[HLSSegment, ...]

    def __post_init__(self) -> None:
        if self.target_duration_seconds <= 0:
            raise ValueError("Target durations must be positive")

        if not self.segments:
            raise ValueError("Media playlist must contain segments")

    @property
    def duration_seconds(self) -> Decimal:
        return sum(
            (segment.duration_seconds for segment in self.segments),
            start=Decimal(0),
        )

    @property
    def media_size_bytes(self) -> int:
        return sum(segment.size_bytes for segment in self.segments)

    @property
    def average_bit_rate(self) -> int:
        return ceil(self.media_size_bytes * 8 / self.duration_seconds)

    @property
    def peak_bit_rate(self) -> int:
        minimum_duration = Decimal(self.target_duration_seconds) / 2
        maximum_duration = Decimal(self.target_duration_seconds) * 3 / 2

        peak = Decimal(0)

        for start in range(len(self.segments)):
            duration = Decimal(0)
            size_bits = 0

            for index in range(start, len(self.segments)):
                segment = self.segments[index]

                duration += segment.duration_seconds
                size_bits += segment.size_bits

                if duration > maximum_duration:
                    break

                if duration >= minimum_duration:
                    peak = max(peak, size_bits / duration)

        if peak == 0:
            raise ValueError("Unable to calculate peak segment bitrate")

        return ceil(peak)
