"""Supported video delivery strategies."""

from enum import StrEnum


class VideoDelivery(StrEnum):
    PROGRESSIVE = "progressive"
    ADAPTIVE = "adaptive"
