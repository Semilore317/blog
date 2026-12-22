"""Resolve and verify the local assets referenced by a manifest"""

from pathlib import Path
from typing import ClassVar

from blog_media.core.models.asset_identity import AssetIdentity
from blog_media.core.models.staged_asset import StagedAsset
from blog_media.core.services.asset_hasher import AssetHasher
from blog_media.core.services.asset_staging import AssetStaging
from blog_media.manifests.schemas.image_manifest import ImageManifest, ImageVariant
from blog_media.manifests.schemas.media_manifest import MediaManifest
from blog_media.manifests.schemas.video_manifest import AssetReference, ProgressiveVideoVariant


class ManifestAssetResolver:
    __slots__ = ("_staging",)

    CONTENT_TYPES: ClassVar[dict[str, str]] = {
        ".avif": "image/avif",
        ".webp": "image/webp",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".mp4": "video/mp4",
        ".m3u8": "application/vnd.apple.mpegurl",
        ".m4s": "video/iso.segment",
        ".vtt": "text/vtt",
    }

    def __init__(self, *, staging: AssetStaging) -> None:
        self._staging = staging

    def resolve(self, manifest: MediaManifest) -> tuple[StagedAsset, ...]:
        identity = AssetIdentity(media_id=manifest.id, version=manifest.asset_version)

        references = self._collect_references(manifest)

        return tuple(
            self._resolve_asset(
                identity=identity,
                reference=reference,
            )
            for reference in references
        )

    @staticmethod
    def _collect_references(manifest: MediaManifest) -> tuple[AssetReference | ImageVariant, ...]:
        if isinstance(manifest, ImageManifest):
            return manifest.variants

        references: list[AssetReference | ImageVariant] = [
            manifest.poster,
            *manifest.caption_tracks,
        ]

        for variant in manifest.variants:
            if isinstance(variant, ProgressiveVideoVariant):
                references.append(variant)
            else:
                references.append(
                    AssetReference(
                        path=variant.playlist_path,
                        size_bytes=variant.size_bytes,
                        checksum=variant.checksum,
                    )
                )

                references.extend(variant.dependencies)

        return tuple(references)

    def _resolve_asset(
        self, *, identity: AssetIdentity, reference: AssetReference | ImageVariant
    ) -> StagedAsset:
        prefix = f"{identity.prefix}/"

        if not reference.path.startswith(prefix):
            raise ValueError("Asset does not belong to this media version")

        relative_path = reference.path[len(prefix) :]

        path = self._staging.destination(identity, relative_path)

        content_type = self.CONTENT_TYPES.get(Path(relative_path).suffix)

        if content_type is None:
            raise ValueError(f"Unsupported asset format: {relative_path}")

        if not path.is_file():
            raise FileNotFoundError(f"Missing staged asset: {path}")

        if path.stat().st_size != reference.size_bytes:
            raise ValueError(f"Asset size mismatch: {path}")

        if AssetHasher.hash_file(path) != reference.checksum:
            raise ValueError(f"Asset checksum mismatch: {path}")

        return StagedAsset(
            path=path,
            object_key=reference.path,
            content_type=content_type,
            size_bytes=reference.size_bytes,
            checksum=reference.checksum,
        )
