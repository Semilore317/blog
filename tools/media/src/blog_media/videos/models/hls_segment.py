"""An encoded HLS media segment."""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class HLSSegment:
    path: Path
    duration_seconds: Decimal
    size_bytes: int

    def __post_init__(self) -> None:
        if not self.duration_seconds.is_finite() or self.duration_seconds <= 0:
            raise ValueError("Segment duration must be finite and positive")

        if self.size_bytes <= 0:
            raise ValueError("Segmente must contain media data")

    @property
    def size_bits(self) -> int:
        return self.size_bytes * 8

    @property
    def bit_rate(self) -> Decimal:
        return self.size_bits / self.duration_seconds
