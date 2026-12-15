"""External representation of FFprobe container metadata."""

from blog_media.videos.schemas.ffprobe_schema import FFprobeSchema


class FFprobeFormat(FFprobeSchema):
    format_name: str
    duration: str | None = None
    start_time: str | None = None
    size: str | None = None
    bit_rate: str | None = None
