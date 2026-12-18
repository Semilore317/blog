"""External representation of an FFprobe media stream."""

from pydantic import Field

from blog_media.videos.schemas.ffprobe_disposition import FFprobeDisposition
from blog_media.videos.schemas.ffprobe_schema import FFprobeSchema
from blog_media.videos.schemas.ffprobe_side_data import FFprobesideData


class FFprobeStream(FFprobeSchema):
    index: int
    codec_type: str
    codec_name: str | None = None
    codec_tag_string: str | None = None
    extradata: str | None = None

    time_base: str | None = None
    duration_ts: int | None = None
    duration: str | None = None
    bit_rate: str | None = None

    # Video-specific fields.
    width: int | None = None
    height: int | None = None
    pix_fmt: str | None = None
    avg_frame_rate: str | None = None
    r_frame_rate: str | None = None
    sample_aspect_ratio: str | None = None
    nb_frames: str | None = None

    # Audio-specifc fields
    sample_rate: str | None = None
    channels: int | None = None
    channel_layout: str | None = None

    disposition: FFprobeDisposition = Field(default_factory=FFprobeDisposition)

    side_data_list: tuple[FFprobesideData, ...] = ()
