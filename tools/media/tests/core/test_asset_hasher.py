import hashlib
from pathlib import Path

from assertpy import assert_that

from blog_media.core.services.asset_hasher import (
    AssetHasher,
    ProcessingRecipe,
)


def test_hash_file(tmp_path: Path) -> None:
    content = b"Abraham's blog media pipeline"
    source = tmp_path / "source.bin"
    source.write_bytes(content)
    expected = hashlib.sha256(content).hexdigest()

    actual = AssetHasher.hash_file(source)

    assert_that(actual).is_equal_to(expected)


def test_hash_file_multiple_chunks(tmp_path: Path) -> None:
    # Arrange
    content = b"a" * (AssetHasher.CHUNK_SIZE * 2 * 17)

    source = tmp_path / "large.bin"
    source.write_bytes(content)
    expected = hashlib.sha256(content).hexdigest()

    actual = AssetHasher.hash_file(source)

    assert_that(actual).is_equal_to(expected)


def test_recipe_serialization_is_independent_of_key_order() -> None:
    first: ProcessingRecipe = {
        "quality": 80,
        "format": "webp",
    }

    second: ProcessingRecipe = {
        "format": "webp",
        "quality": 80,
    }

    first_result = AssetHasher.serialize_recipe(first)
    second_result = AssetHasher.serialize_recipe(second)

    assert_that(first_result).is_equal_to(second_result)


def test_asset_version_changes_when_recipe_changes() -> None:
    source_hash = hashlib.sha256(b"source").hexdigest()

    first = AssetHasher.asset_version(source_hash, {"quality": 80})
    second = AssetHasher.asset_version(source_hash, {"quality": 90})

    assert_that(first).is_not_equal_to(second)
