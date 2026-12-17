"""Narrow ports owned by the image catalog."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from story_game.application.contracts import OperationResult
from story_game.domain import StableId

from .errors import ImageCatalogError
from .models import (
    CatalogUpsertCounts,
    ImageCatalogData,
    ImageGenerationSetting,
    ImageGenerationSettingVersion,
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


class ImageSettingStoreError(Exception):
    """Base failure exposed by the image-setting persistence ports."""


@dataclass(frozen=True, slots=True)
class NewImageGenerationSettingVersion:
    version_id: StableId
    setting: ImageGenerationSetting
    created_at: datetime
    created_by: str | None


class ImageGenerationSettingReader(Protocol):
    def active(self) -> ImageGenerationSettingVersion | None: ...

    def history(self) -> tuple[ImageGenerationSettingVersion, ...]:
        """Every version, newest first."""
        ...


class ImageGenerationSettingWriter(Protocol):
    def append(self, new: NewImageGenerationSettingVersion) -> ImageGenerationSettingVersion:
        """Store ``new`` as the active version and deactivate the previous one, atomically."""
        ...


__all__ = [
    "ImageGenerationSettingReader",
    "ImageGenerationSettingWriter",
    "ImageSettingStoreError",
    "NewImageGenerationSettingVersion",
    "ImageCatalogParser",
    "ImageCatalogReader",
    "ImageCatalogStoreError",
    "ImageCatalogWriter",
]
