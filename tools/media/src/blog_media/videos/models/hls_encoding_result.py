"""Result of a complete adaptive HLS encoding operaiton."""

from dataclasses import dataclass
from pathlib import Path

from blog_media.videos.models.hls_variant import HLSVariant


@dataclass(frozen=True, slots=True, kw_only=True)
class HLSEncodingResult:
    master_playlist: Path
    variants: tuple[HLSVariant, ...]
