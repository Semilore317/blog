"""Generate a master playlst for adaptive HLS delivery."""

from pathlib import Path

from blog_media.videos.models.hls_variant import HLSVariant


class HLSMasterPlaylistWriter:
    @staticmethod
    def write(*, destination: Path, variants: tuple[HLSVariant, ...]) -> Path:
        if not variants:
            raise ValueError("Master playlist requires at least one variant")

        if destination.suffix != ".m3u8":
            raise ValueError("Expecte an M3U8 destination")

        root = destination.parent.resolve(strict=True)
        destination = root / destination.name

        names = tuple(variant.rendition.name for variant in variants)

        if len(names) != len(set(names)):
            raise ValueError("Duplicate HLS variants")

        ordered = sorted(
            variants,
            key=lambda variant: variant.rendition.dimensions.pixel_count,
        )

        lines = [
            "#EXTM3U",
            "#EXT-X-VERSION:7",
            "#EXT-X-INDEPENDENT-SEGMENTS",
        ]

        for variant in ordered:
            expected_path = root / variant.rendition.name / "index.m3u8"

            if variant.media.path != expected_path:
                raise ValueError("Unexpected media playlist location")

            if not expected_path.is_file():
                raise ValueError("Missing variant media playlist")

            lines.append(HLSMasterPlaylistWriter._stream_information(variant))

            lines.append(expected_path.relative_to(root).as_posix())

        with destination.open(
            "x",
            encoding="utf-8",
            newline="\n",
        ) as output:
            output.write("\n".join(lines) + "\n")

        return destination

    @staticmethod
    def _stream_information(variant: HLSVariant) -> str:
        width, height = variant.rendition.dimensions.as_tuple()

        frame_rate = float(variant.rendition.frame_rate)

        codecs = ",".join(variant.codecs)

        attributes = ",".join(
            (
                f"BANDWIDTH={variant.media.peak_bit_rate}",
                f"AVERAGE-BANDWIDTH={variant.media.average_bit_rate}",
                f"RESOLUTION={width}x{height}",
                f"FRAME-RATE={frame_rate:.3f}",
                f'CODECS="{codecs}"',
            )
        )

        return f"#EXT-X-STREAM-INF:{attributes}"
