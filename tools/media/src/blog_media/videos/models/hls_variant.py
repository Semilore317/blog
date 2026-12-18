"""A generated HLS variant with measured delivery properties."""

from dataclasses import dataclass

from blog_media.videos.models.hls_media_playlist import HLSMediaPlaylist
from blog_media.videos.models.video_rendition import VideoRendition


@dataclass(frozen=True, slots=True, kw_only=True)
class HLSVariant:
    rendition: VideoRendition
    media: HLSMediaPlaylist
    codecs: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.rendition.target_bit_rate is None:
            raise ValueError("HLS variant requires an adaptive rendition")

        if not self.codecs:
            raise ValueError("HLS variant requires codec identifier")
