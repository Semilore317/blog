"""Plan responsive image derivatives"""

from blog_media.images.dimensions import ImageDimensions
from blog_media.images.formats import ImageFormat
from blog_media.images.recipe import ImageRecipe


class ImagePlanner:
    @staticmethod
    def plan(source: ImageDimensions, recipe: ImageRecipe) -> tuple[ImageDimensions, ...]:
        widths = tuple(sorted({min(width, source.width) for width in recipe.widths}))

        return tuple(source.scaled_to_width(width) for width in widths)

    @staticmethod
    def plan_formats(
        recipe: ImageRecipe,
        *,  # all parameters following * must be supplied by name
        has_alpha: bool,
    ) -> tuple[ImageFormat, ...]:
        formats = (
            ImageFormat.PNG if has_alpha and not format_.supports_alpha else format_
            for format_ in recipe.formats
        )

        return tuple(dict.fromkeys(formats))
