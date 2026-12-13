"""Inspection of source raster images."""

from pathlib import Path

from PIL import Image

from blog_media.images.models.image_info import ImageInfo


class ImageInspector:
    @staticmethod
    def inspect(source: Path) -> ImageInfo:
        with Image.open(source) as image:
            image_format = image.format

            if image_format is None:
                raise ValueError("Unable to identify image format")

            return ImageInfo(
                format=image_format,
                mode=image.mode,
                width=image.width,
                height=image.height,
                frame_count=getattr(image, "n_frames", 1),
                size_bytes=source.stat().st_size,
            )
