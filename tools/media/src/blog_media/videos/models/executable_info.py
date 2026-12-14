"""Information about an external media executable"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutableInfo:
    path: Path
    version: str
    build_information: str

    def __post_init__(self) -> None:
        if not self.path.is_absolute():
            raise ValueError("Executable path must be absolute")

        if not self.version.strip():
            raise ValueError("Executable version must not be empty")

        if not self.build_information.strip():
            raise ValueError("Build information must not be empty")
