"""Outcome of publishing an immutable asset"""

from enum import StrEnum


class UploadStatus(StrEnum):
    UPLOADED = "uploaded"
    SKIPPED = "skipped"
