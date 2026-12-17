"""The image-catalog operations the HTTP adapter needs, grouped as one value."""

from __future__ import annotations

from dataclasses import dataclass

from .import_image_catalog import ImportImageCatalog
from .list_image_catalog import ListImageCatalog


@dataclass(frozen=True, slots=True)
class ImageCatalogOperations:
    import_catalog: ImportImageCatalog
    list: ListImageCatalog


__all__ = ["ImageCatalogOperations"]
