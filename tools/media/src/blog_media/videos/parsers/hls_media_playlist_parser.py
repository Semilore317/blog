"""Parse and validate locally generated HLS VOD playlists."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from blog_media.videos.models.hls_media_playlist import HLSMediaPlaylist
from blog_media.videos.models.hls_segment import HLSSegment


class HLSMediaPlaylistParser:
    @classmethod
    def parse(cls, path: Path) -> HLSMediaPlaylist:
        path = path.resolve(strict=True)

        lines = path.read_text(encoding="utf-8").splitlines()

        if len(lines) < 10:
            raise ValueError("Incomplete HLS media playlist")

        if lines[:2] != ["#EXTM3U", "#EXT-X-VERSION:7"]:
            raise ValueError("Unsupported HLS playlist header")

        target_duration = cls._parse_target_duration(lines[2])

        expected_headers = [
            "#EXT-X-MEDIA-SEQUENCE:0",
            "#EXT-X-PLAYLIST-TYPE:VOD",
            "#EXT-X-INDEPENDENT-SEGMENTS",
            '#EXT-X-MAP:URI="init.mp4"',
        ]

        if lines[3:7] != expected_headers:
            raise ValueError("Unexpected HLS playlist structure")

        if lines[-1] != "#EXT-X-ENDLIST":
            raise ValueError("Incomplete VOD playlist")

        initialization_path = cls._require_file(path.parent / "init.mp4")

        entries = lines[7:-1]

        if len(entries) % 2:
            raise ValueError("Incomplete HLS segment entry")

        segments: list[HLSSegment] = []

        for index in range(0, len(entries), 2):
            duration = cls._parse_duration(
                entries[index],
                target_duration=target_duration,
            )

            expected_name = f"segment-{len(segments):06d}.m4s"

            if entries[index + 1] != expected_name:
                raise ValueError("Unexpected HLS segment filename")

            segment_path = cls._require_file(path.parent / expected_name)

            segments.append(
                HLSSegment(
                    path=segment_path,
                    duration_seconds=duration,
                    size_bytes=segment_path.stat().st_size,
                )
            )

        return HLSMediaPlaylist(
            path=path,
            initialization_path=initialization_path,
            target_duration_seconds=target_duration,
            segments=tuple(segments),
        )

    @staticmethod
    def _parse_target_duration(line: str) -> int:
        prefix = "#EXT-X-TARGETDURATION:"

        if not line.startswith(prefix):
            raise ValueError("Missing HLS target duration")

        duration = int(line.removeprefix(prefix))

        if duration <= 0:
            raise ValueError("Invalid HLS target duration")

        return duration

    @staticmethod
    def _parse_duration(
        line: str,
        *,
        target_duration: int,
    ) -> Decimal:
        prefix, separator, value = line.partition(":")

        if prefix != "#EXTINF" or not separator or not value.endswith(","):
            raise ValueError("Invalid HLS segment duration entry")

        try:
            duration = Decimal(value.removesuffix(","))
        except InvalidOperation as error:
            raise ValueError("Invalid segment duration") from error

        if not duration.is_finite() or duration <= 0:
            raise ValueError("Invalid segment duration")

        rounded = duration.to_integral_value(rounding=ROUND_HALF_UP)

        if rounded > target_duration:
            raise ValueError("Segment exceeds HLS target duration")

        return duration

    @staticmethod
    def _require_file(path: Path) -> Path:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or invalid HLS file: {path}")

        if path.stat().st_size <= 0:
            raise ValueError(f"Empty HLS file: {path}")

        return path
