"""Narrow ports owned by the image catalog."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from story_game.application.contracts import OperationResult

from .errors import ImageCatalogError
from .models import (
    CatalogUpsertCounts,
    ImageCatalogData,
    ImageLoraEntry,
    ImageModelEntry,
)


class ImageCatalogStoreError(Exception):
    """Base failure exposed by the image-catalog persistence ports."""


class ImageCatalogParser(Protocol):
    def parse(self, text: str) -> OperationResult[ImageCatalogData, ImageCatalogError]: ...


class ImageCatalogReader(Protocol):
    def list_models(self) -> tuple[ImageModelEntry, ...]: ...

    def list_loras(self) -> tuple[ImageLoraEntry, ...]: ...


class ImageCatalogWriter(Protocol):
    def upsert(self, data: ImageCatalogData, now: datetime) -> CatalogUpsertCounts:
        """Add or update entries in one transaction; entries missing in ``data`` stay."""
        ...


__all__ = [
    "ImageCatalogParser",
    "ImageCatalogReader",
    "ImageCatalogStoreError",
    "ImageCatalogWriter",
]
