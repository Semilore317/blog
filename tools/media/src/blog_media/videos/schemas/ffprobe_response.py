"""Root schema for FFprobe JSON output"""

from blog_media.videos.schemas.ffprobe_format import FFprobeFormat
from blog_media.videos.schemas.ffprobe_schema import FFprobeSchema
from blog_media.videos.schemas.ffprobe_stream import FFprobeStream


class FFprobeResponse(FFprobeSchema):
    streams: tuple[FFprobeStream, ...]
    format: FFprobeFormat
