"""Metadata describing a staged video caption track."""

from dataclasses import dataclass

from blog_media.core.models.staged_asset import StagedAsset


@dataclass(frozen=True, slots=True, kw_only=True)
class StagedCaptionTrack:
    asset: StagedAsset
    language: str
    label: str
    is_default: bool
