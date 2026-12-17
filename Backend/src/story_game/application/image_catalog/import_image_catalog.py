"""Import a catalog file into the stored image catalog."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import ImageCatalogError, ImageCatalogErrorKind
from .models import ImageCatalogImported, ImportImageCatalogRequest
from .ports import ImageCatalogParser, ImageCatalogStoreError, ImageCatalogWriter


class ImportImageCatalog:
    """Parse the file, then upsert it; repeating the same import is safe."""

    def __init__(
        self,
        parser: ImageCatalogParser,
        writer: ImageCatalogWriter,
        now: Callable[[], datetime],
    ) -> None:
        self._parser = parser
        self._writer = writer
        self._now = now

    def apply(
        self, request: ImportImageCatalogRequest
    ) -> OperationResult[ImageCatalogImported, ImageCatalogError]:
        parsed = self._parser.parse(request.text)
        if isinstance(parsed, Failure):
            return parsed
        try:
            counts = self._writer.upsert(parsed.data, self._now())
        except ImageCatalogStoreError:
            return Failure(
                ImageCatalogError(
                    ImageCatalogErrorKind.STORE_UNAVAILABLE,
                    "Der Bildkatalog konnte nicht gespeichert werden.",
                )
            )
        return Success(ImageCatalogImported(counts, parsed.data.skipped))


__all__ = ["ImportImageCatalog"]
