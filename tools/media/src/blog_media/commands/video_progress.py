"""Terminal presentation of video encoding progress."""

from decimal import ROUND_CEILING, Decimal

from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TimeElapsedColumn

from blog_media.videos.models.encoding_progress import EncodingProgress


class VideoProgressReporter:
    __slots__ = ("_display", "_duration", "_task_id")

    def __init__(
        self,
        *,
        display: Progress,
        description: str,
        duration: Decimal,
    ) -> None:
        if not duration.is_finite() or duration <= 0:
            raise ValueError("Duration must be finite and positive")

        self._display = display
        self._duration = duration

        self._task_id = display.add_task(
            description,
            total=1.0,
            fps="-- fps",
            speed="--x",
            eta="--:--",
        )

    @staticmethod
    def create_display() -> Progress:
        return Progress(
            TextColumn("{task.description}", markup=False),
            BarColumn(),
            TaskProgressColumn(),
            TextColumn("{task.fields[fps]}"),
            TextColumn("{task.fields[speed]}"),
            TimeElapsedColumn(),
            TextColumn("ETA: {task.fields[eta]}"),
            console=Console(stderr=True),
        )

    def update(self, progress: EncodingProgress) -> None:
        completion = progress.completion_fraction(self._duration)
        remaining = progress.estimated_remaining_seconds(self._duration)

        fps = progress.processing_fps
        speed = progress.speed

        self._display.update(
            self._task_id,
            completed=float(completion) if completion is not None else None,
            fps=f"{fps:.1f} fps" if fps is not None else "-- fps",
            speed=f"{speed:.2f}x" if speed is not None else "--x",
            eta=self._format_remaining(remaining),
        )

    def complete(self) -> None:
        self._display.update(self._task_id, completed=1.0, eta="00:00")

    @staticmethod
    def _format_remaining(seconds: Decimal | None) -> str:
        if seconds is None:
            return "--:--"

        total_seconds = int(seconds.to_integral_value(rounding=ROUND_CEILING))

        minutes, seconds_remainder = divmod(total_seconds, 60)
        hours, minutes = divmod(minutes, 60)

        if hours:
            return f"{hours:02d}:{seconds_remainder:02d}"

        return f"{minutes:02d}:{seconds_remainder:02d}"
