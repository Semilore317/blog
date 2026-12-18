"""A snapshot of video encoding progress."""

from dataclasses import dataclass
from decimal import Decimal

from blog_media.videos.enums.encoding_status import EncodingStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class EncodingProgress:
    status: EncodingStatus

    # FFMpeg can report unavailable info using N/A
    # hence these are optional
    frame_count: int | None
    processing_fps: Decimal | None
    output_time_seconds: Decimal | None
    speed: Decimal | None

    total_size_bytes: int | None
    duplicated_frames: int | None
    dropped_frames: int | None

    def __post_init__(self) -> None:
        for value in (
            self.frame_count,
            self.total_size_bytes,
            self.duplicated_frames,
            self.dropped_frames,
        ):
            if value is not None and value < 0:
                raise ValueError("Invalid negative counter")

        for value in (self.processing_fps, self.speed):
            if value is not None and (not value.is_finite() or value < 0):
                raise ValueError("Invalid processing metric")

    @property
    def is_final(self) -> bool:
        return self.status is EncodingStatus.END

    # completion = processed media time / total media duration
    def completion_fraction(self, duration_seconds: Decimal) -> Decimal | None:
        if not duration_seconds.is_finite() or duration_seconds <= 0:
            raise ValueError("Duration must be finite and positive")

        if self.output_time_seconds is None:
            return None

        return min(Decimal(1), max(Decimal(0), self.output_time_seconds / duration_seconds))

    # ETA = remaining media duration / processing speed
    def estimated_remaining_seconds(
        self,
        duration_seconds: Decimal,
    ) -> Decimal | None:
        completion = self.completion_fraction(duration_seconds)

        if completion is None:
            return None

        if completion >= 1:
            return Decimal(0)

        if self.speed is None or self.speed <= 0:
            return None

        remaining_media = duration_seconds * (1 - completion)

        return remaining_media / self.speed
