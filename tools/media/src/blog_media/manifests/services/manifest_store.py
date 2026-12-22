"""Read, validate and persist publication manifests"""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import TypeAdapter

from blog_media.manifests.schemas.media_manifest import MediaManifest


class ManifestStore:
    _adapter: TypeAdapter[MediaManifest] = TypeAdapter(MediaManifest)

    @classmethod
    def read(cls, source: Path) -> MediaManifest:
        return cls._adapter.validate_json(source.read_bytes())

    @classmethod
    def write(
        cls,
        *,
        manifest: MediaManifest,
        destination: Path,
    ) -> bool:
        if destination.suffix != ".json":
            raise ValueError("Manifest destination must be a JSON file")

        if destination.is_symlink():
            raise ValueError("Manifest destination must not be a symlink")

        payload = (
            manifest.model_dump_json(
                by_alias=True,
                exclude_none=True,
                indent=2,
            )
            + "\n"
        ).encode("utf-8")

        # validate the complete serialized representation before writing
        validated = cls._adapter.validate_json(payload)

        if destination.exists():
            existing = cls.read(destination)

            if existing.id != validated.id:
                raise ValueError("Cannot replace an unrelated media manifest")

            if existing.type != validated.type:
                raise ValueError("Cannot change the media type")

            if destination.read_bytes() == payload:
                return False

        destination.parent.mkdir(parents=True, exist_ok=True)
        cls._atomic_write(destination=destination, payload=payload)

        return True

    @staticmethod
    def _atomic_write(
        *,
        destination: Path,
        payload: bytes,
    ) -> None:
        temporary_path: Path | None = None

        try:
            with NamedTemporaryFile(
                mode="wb",
                dir=destination.parent,
                prefix=f".{destination.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)

                temporary.write(payload)
                temporary.flush()

                os.fsync(temporary.fileno())

            os.replace(temporary_path, destination)

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
