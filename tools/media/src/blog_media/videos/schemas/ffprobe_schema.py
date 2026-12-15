"""Shared validation policy for FFprobe schemas."""

from pydantic import BaseModel, ConfigDict


class FFprobeSchema(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="ignore",
        frozen=True,
    )
