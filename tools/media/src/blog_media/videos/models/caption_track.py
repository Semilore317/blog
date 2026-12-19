"""Author-supplied caption track metadata."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class CaptionTrack:
    source: Path
    language: str
    label: str
    is_default: bool = False

    def __post_init__(self) -> None:
        if self.source.suffix.lower() != ".vtt":
            raise ValueError("Caption source must be a WebVTT file")

        if (
            re.fullmatch(
                r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*",
                self.language,
            )
            is None
        ):
            raise ValueError("Unsupported caption language tag")

    @property
    def relative_path(self) -> str:
        return f"captions/{self.language.lower()}.vtt"
