"""Local staging of generated publication assets."""

from pathlib import Path

from blog_media.core.models.asset_identity import AssetIdentity


class AssetStaging:
    __slots__ = ("_root",)

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    @property
    def root(self) -> Path:
        return self._root

    def destination(
        self,
        identity: AssetIdentity,
        relative_path: str,
    ) -> Path:
        object_key = identity.object_key(relative_path)

        destination = (self._root / object_key).resolve()

        if not destination.is_relative_to(self._root):
            raise ValueError("Asset destination escapes staging directory")
        return destination

    def prepare(
        self,
        identity: AssetIdentity,
        relative_path: str,
    ) -> Path:
        destination = self.destination(identity, relative_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        return destination
