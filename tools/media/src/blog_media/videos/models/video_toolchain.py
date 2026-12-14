"""Generate executables required for video processing."""

from dataclasses import dataclass

from blog_media.core.services.asset_hasher import ProcessingRecipe
from blog_media.videos.models.executable_info import ExecutableInfo


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoToolchain:
    ffmpeg: ExecutableInfo
    ffprobe: ExecutableInfo

    def to_processing_recipe(self) -> ProcessingRecipe:
        return {
            "ffmpeg": {
                "version": self.ffmpeg.version,
                "build_information": self.ffmpeg.build_information,
            },
            "ffprobe": {
                "version": self.ffprobe.version,
                "build_information": self.ffprobe.build_information,
            },
        }
