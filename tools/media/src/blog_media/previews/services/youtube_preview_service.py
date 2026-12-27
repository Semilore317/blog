"""Retrieve preview metadata from YouTube."""

from urllib.parse import urlsplit

import httpx

from blog_media.previews.schemas.youtube_preview import YouTubePreview


class YouTubePreviewService:
    ENDPOINT = "https://www.youtube.com/oembed"

    ALLOWED_HOSTS = frozenset(
        {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "youtu.be",
        }
    )

    MAX_RESPONSE_BYTES = 64 * 1024

    @classmethod
    def fetch(cls, url: str) -> YouTubePreview:
        parsed = urlsplit(url)

        if parsed.scheme != "https" or parsed.netloc not in cls.ALLOWED_HOSTS:
            raise ValueError("Expected a valid HTTPS YouTube URL")

        content = bytearray()

        with httpx.stream(
            "GET",
            cls.ENDPOINT,
            params={
                "url": url,
                "format": "json",
            },
            timeout=15.0,
            follow_redirects=False,
        ) as response:
            response.raise_for_status()

            for chunk in response.iter_bytes():
                content.extend(chunk)

                if len(content) > cls.MAX_RESPONSE_BYTES:
                    raise ValueError("YouTube preview response is too large")

        return YouTubePreview.model_validate_json(bytes(content))
