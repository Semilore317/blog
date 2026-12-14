"""Orchestrate responsive image processing and staging."""

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from PIL import Image

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.services.asset_hasher import AssetHasher
from blog_media.core.services.asset_staging import AssetStaging
from blog_media.images.config.image_recipe import ImageRecipe
from blog_media.images.enums.image_format import ImageFormat
from blog_media.images.models.image_derivative import ImageDerivative
from blog_media.images.models.image_dimensions import ImageDimensions
from blog_media.images.models.image_processing_result import ImageProcessingResult
from blog_media.images.services.image_encoder import ImageEncoder
from blog_media.images.services.image_environment import ImageEnvironment
from blog_media.images.services.image_normalizer import ImageNormalizer
from blog_media.images.services.image_planner import ImagePlanner
from blog_media.images.services.image_resizer import ImageResizer


class ImageProcessor:
    __slots__ = ("_staging",)

    def __init__(self, *, staging: AssetStaging) -> None:
        self._staging = staging

    def process(
        self, *, source: Path, media_id: UUID, recipe: ImageRecipe
    ) -> ImageProcessingResult:
        effective_recipe = recipe.to_processing_recipe()
        effective_recipe["environment"] = ImageEnvironment.describe()

        source_hash = AssetHasher.hash_file(source)

        identity = AssetIdentity(
            media_id=media_id,
            version=AssetHasher.asset_version(
                source_hash,
                effective_recipe,
            ),
        )

        normalized = ImageNormalizer.normalize(source)

        try:
            source_dimensions = ImageDimensions(
                width=normalized.width,
                height=normalized.height,
            )

            dimensions = ImagePlanner.plan(
                source_dimensions,
                recipe,
            )

            formats = ImagePlanner.plan_formats(
                recipe,
                has_alpha=normalized.mode == "RGBA",
            )

            derivatives = self._generate_derivatives(
                image=normalized,
                identity=identity,
                dimensions=dimensions,
                formats=formats,
                recipe=recipe,
            )

            if AssetHasher.hash_file(source) != source_hash:
                raise RuntimeError("Source image changed during processing")

            return ImageProcessingResult(
                identity=identity,
                source_dimensions=source_dimensions,
                derivatives=derivatives,
            )
        finally:
            normalized.close()

    def _generate_derivatives(
        self,
        *,
        image: Image.Image,
        identity: AssetIdentity,
        dimensions: tuple[ImageDimensions, ...],
        formats: tuple[ImageFormat, ...],
        recipe: ImageRecipe,
    ) -> tuple[ImageDerivative, ...]:
        derivatives: list[ImageDerivative] = []

        for size in dimensions:
            resized = ImageResizer.resize(image, size)

            try:
                for format_ in formats:
                    derivative = self._encode_derivative(
                        image=resized,
                        identity=identity,
                        dimensions=size,
                        format_=format_,
                        recipe=recipe,
                    )

                    derivatives.append(derivative)
            finally:
                resized.close()

        return tuple(derivatives)

    def _encode_derivative(
        self,
        *,
        image: Image.Image,
        identity: AssetIdentity,
        dimensions: ImageDimensions,
        format_: ImageFormat,
        recipe: ImageRecipe,
    ) -> ImageDerivative:
        filename = f"{dimensions.width}.{format_.value}"

        destination = self._staging.prepare(
            identity,
            filename,
        )

        with TemporaryDirectory(
            prefix=".encoding-",
            dir=destination.parent,
        ) as directory:
            temporary = Path(directory) / filename

            ImageEncoder.encode(
                image,
                temporary,
                format_,
                recipe,
            )

            with Image.open(temporary) as decoded:
                decoded.load()

                if decoded.size != dimensions.as_tuple():
                    raise RuntimeError("Encoded image dimensions do not match the plan")

                if decoded.format != format_.pillow_format:
                    raise RuntimeError("Encoded image format does not match the plan")

                if image.mode == "RGBA" and not decoded.has_transparency_data:
                    raise RuntimeError("Encoded image lost its transparency channel")

            checksum = AssetHasher.hash_file(temporary)
            size_bytes = temporary.stat().st_size

            destination = self._staging.finalize(
                temporary=temporary,
                identity=identity,
                relative_path=filename,
            )

        return ImageDerivative(
            path=destination,
            object_key=identity.object_key(filename),
            format=format_,
            dimensions=dimensions,
            size_bytes=size_bytes,
            checksum=checksum,
        )
