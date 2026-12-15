"""External representation of stream disposition flags."""

from typing import Literal

from blog_media.videos.schemas.ffprobe_schema import FFprobeSchema


class FFprobeDisposition(FFprobeSchema):
    # literal specifies the accepted set of values
    default: Literal[0, 1] = 0
    attached_pic: Literal[0, 1] = 0
