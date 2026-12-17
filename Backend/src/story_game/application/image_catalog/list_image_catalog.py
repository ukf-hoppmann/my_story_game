"""Read the stored image catalog."""

from __future__ import annotations

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import ImageCatalogError, ImageCatalogErrorKind
from .models import ImageCatalogView, ListImageCatalogRequest
from .ports import ImageCatalogReader, ImageCatalogStoreError


class ListImageCatalog:
    def __init__(self, reader: ImageCatalogReader) -> None:
        self._reader = reader

    def apply(
        self, request: ListImageCatalogRequest
    ) -> OperationResult[ImageCatalogView, ImageCatalogError]:
        try:
            return Success(ImageCatalogView(self._reader.list_models(), self._reader.list_loras()))
        except ImageCatalogStoreError:
            return Failure(
                ImageCatalogError(
                    ImageCatalogErrorKind.STORE_UNAVAILABLE,
                    "Der Bildkatalog konnte nicht gelesen werden.",
                )
            )


__all__ = ["ListImageCatalog"]
