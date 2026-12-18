"""Status reported by FFmpeg's progress protocol"""

from enum import StrEnum


class EncodingStatus(StrEnum):
    CONTINUE = "continue"
    END = "end"
