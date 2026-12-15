"""Properties shared by media streams."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True, slots=True, kw_only=True)
class StreamInfo:
    index: int
    codec_name: str | None
    time_base: Fraction | None
    duration_ts: int | None
    duration_seconds: Decimal | None
    bit_rate: int | None
    is_default: bool

    def __post_init__(self) -> None:
        if self.index < 0:
            raise ValueError("Stream index cannot be negative")

        if self.time_base is not None and self.time_base <= 0:
            raise ValueError("Time base must be positive")

        if self.duration_ts is not None and self.duration_ts < 0:
            raise ValueError("Stream duration cannot be negative")

        assert self.duration_seconds is not None
        if self.duration_ts is not None and (
            not self.duration_seconds.is_finite() or self.duration_seconds < 0
        ):
            raise ValueError("Invalid stream duration")

        if self.bit_rate is not None and self.bit_rate <= 0:
            raise ValueError("Bitrate must be positive")
