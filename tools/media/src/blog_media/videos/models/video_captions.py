"""Caption collection and accessibility requirements."""

from dataclasses import dataclass

from blog_media.videos.models.caption_track import CaptionTrack


@dataclass(frozen=True, slots=True, kw_only=True)
class VideoCaptions:
    contains_speech: bool
    tracks: tuple[CaptionTrack, ...] = ()

    def __post_init__(self) -> None:
        if self.contains_speech and not self.tracks:
            raise ValueError("Videos containing speech require captions")

        languages = tuple(track.language.lower() for track in self.tracks)

        if len(languages) != len(set(languages)):
            raise ValueError("Duplicate caption languages")

        if sum(track.is_default for track in self.tracks) > 1:
            raise ValueError("Only one caption track may be the default")
