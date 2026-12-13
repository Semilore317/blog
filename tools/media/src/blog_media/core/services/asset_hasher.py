"""Hashing via streaming"""

import hashlib
import json
from pathlib import Path

type JsonValue = str | int | float | bool | list[JsonValue] | dict[str, JsonValue] | None

type ProcessingRecipe = dict[str, JsonValue]


class AssetHasher:
    # 1MiB initial buffer size
    CHUNK_SIZE = 1024 * 1024

    @staticmethod
    def hash_file(path: Path) -> str:
        digest = hashlib.sha256()

        # rb --> read binary
        with path.open("rb") as source:
            while chunk := source.read(AssetHasher.CHUNK_SIZE):
                digest.update(chunk)

        return digest.hexdigest()

    @staticmethod
    def serialize_recipe(recipe: ProcessingRecipe) -> bytes:
        return json.dumps(
            recipe,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")

    @staticmethod
    def asset_version(
        source_hash: str,
        recipe: ProcessingRecipe,
    ) -> str:
        payload: ProcessingRecipe = {
            "versioning_schema": 1,
            "source_hash": source_hash,
            "recipe": recipe,
        }

        serialized = AssetHasher.serialize_recipe(payload)

        return hashlib.sha256(serialized).hexdigest()
