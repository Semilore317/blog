"""Metadata returned by Youtube's oEmbed endpoint."""

from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator


class YouTubePreview(BaseModel):
    title: str = Field(min_length=1)
    author_name: str = Field(min_length=1)
    provider_name: Literal["YouTube"]
    thumbnail_url: str
    thumbnail_width: int = Field(gt=0)
    thumbnail_height: int = Field(gt=0)

    @field_validator("thumbnail_url")
    @classmethod
    def validate_thumbnail_url(cls, value: str) -> str:
        url = urlsplit(value)

        if url.scheme != "https" or url.netloc != "i.ytimg.com":
            raise ValueError("Invaild Youtube thumbnail URL")

        return value
