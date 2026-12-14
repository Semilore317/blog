"""Identify the image processing environment."""

from PIL import __version__ as pillow_version
from PIL import features

from blog_media.core.services.asset_hasher import ProcessingRecipe


class ImageEnvironment:
    @staticmethod
    def describe() -> ProcessingRecipe:
        libraries: ProcessingRecipe = {}

        for name in sorted(features.get_supported()):
            libraries[name] = features.version(name)

        return {
            "pillow": pillow_version,
            "libraries": libraries,
        }
