"""External representation of FFprobe stream side data"""

from blog_media.videos.schemas.ffprobe_schema import FFprobeSchema


class FFprobesideData(FFprobeSchema):
    side_data_type: str
    rotation: int | None = None
