"""The image-catalog operations the HTTP adapter needs, grouped as one value."""

from __future__ import annotations

from dataclasses import dataclass

from .image_setting_operations import (
    GetImageGenerationSetting,
    ListImageGenerationSettingHistory,
    UpdateImageGenerationSetting,
)
from .import_image_catalog import ImportImageCatalog
from .list_image_catalog import ListImageCatalog


@dataclass(frozen=True, slots=True)
class ImageCatalogOperations:
    import_catalog: ImportImageCatalog
    list: ListImageCatalog
    get_setting: GetImageGenerationSetting
    update_setting: UpdateImageGenerationSetting
    setting_history: ListImageGenerationSettingHistory


__all__ = ["ImageCatalogOperations"]
