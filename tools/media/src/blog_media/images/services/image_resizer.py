"""Resize normalized raster images."""

from PIL import Image

from blog_media.images.models.image_dimensions import ImageDimensions


class ImageResizer:
    @staticmethod
    def resize(
        image: Image.Image,
        dimensions: ImageDimensions,
    ) -> Image.Image:
        if dimensions.width > image.width or dimensions.height > image.height:
            raise ValueError("Image upscaling is not permitted")

        if image.size == dimensions.as_tuple():
            return image.copy()

        return image.resize(  # pyright: ignore[reportUnknownMemberType]
            dimensions.as_tuple(),
            resample=Image.Resampling.LANCZOS,
        )
