"""Container-level media information"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class ContainerInfo:
    format_names: tuple[str, ...]
    duration_seconds: Decimal | None
    start_time_seconds: Decimal | None
    size_bytes: int
    bit_rate: int | None

    def __post_init__(self) -> None:
        if not self.format_names:
            raise ValueError("Container must have a format")

        if self.size_bytes <= 0:
            raise ValueError("Container size must be positive")

        if self.duration_seconds is not None and (
            not self.duration_seconds.is_finite() or self.duration_seconds < 0
        ):
            raise ValueError("Invalid container duration")

        if self.start_time_seconds is not None and not self.start_time_seconds.is_finite():
            raise ValueError("Invalid container start time")

        if self.bit_rate is not None and self.bit_rate <= 0:
            raise ValueError("Bitrate must be positive")
