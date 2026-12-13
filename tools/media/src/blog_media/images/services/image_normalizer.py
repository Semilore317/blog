"""Normalize source images for public derivatives."""

import warnings
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms, ImageOps


class ImageNormalizer:
    @staticmethod
    def normalize(source: Path) -> Image.Image:
        with warnings.catch_warnings():
            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning,
            )

            with Image.open(source) as original:
                if getattr(original, "n_frames", 1) != 1:
                    raise ValueError("Multi-frame images are not supported")

                ImageOps.exif_transpose(
                    original,
                    in_place=True,
                )

                return ImageNormalizer._normalize_pixels(original)

    @staticmethod
    def _normalize_pixels(image: Image.Image) -> Image.Image:
        target_mode = "RGBA" if image.has_transparency_data else "RGB"

        embedded_profile = image.info.get("icc_profile")

        if embedded_profile is None:
            normalized = image.convert(target_mode)
        else:
            if not isinstance(embedded_profile, bytes):
                raise ValueError("Invalid embedded ICC profile")

            normalized = ImageNormalizer._convert_profile(
                image,
                embedded_profile,
                target_mode,
            )

        normalized.info.clear()

        return normalized

    @staticmethod
    def _convert_profile(
        image: Image.Image,
        embedded_profile: bytes,
        target_mode: str,
    ) -> Image.Image:
        with BytesIO(embedded_profile) as profile_stream:
            source_profile = ImageCms.ImageCmsProfile(profile_stream)

        destination_profile = ImageCms.ImageCmsProfile(
            ImageCms.createProfile("sRGB")  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        )

        if image.mode in ("P", "PA"):
            working = image.convert(target_mode)
        elif image.mode == "LA":
            working = image.convert("RGBA")
        else:
            working = image.copy()

        try:
            converted = ImageCms.profileToProfile(
                working,
                source_profile,
                destination_profile,
                outputMode=target_mode,
            )

            if converted is None:
                raise RuntimeError("ICC conversion did not return an image")

            return converted
        finally:
            working.close()
