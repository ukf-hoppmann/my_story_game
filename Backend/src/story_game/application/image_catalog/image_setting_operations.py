"""Read and change the admin's image-generation setting."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.domain import StableId

from .errors import ImageSettingError
from .models import ImageGenerationSetting, ImageGenerationSettingVersion
from .ports import (
    ImageCatalogReader,
    ImageCatalogStoreError,
    ImageGenerationSettingReader,
    ImageGenerationSettingWriter,
    ImageSettingStoreError,
    NewImageGenerationSettingVersion,
)
from .setting_rules import (
    ImageSettingErrorKind,
    normalize_image_generation_setting,
    validate_image_generation_setting,
)


def _store_unavailable(text: str) -> Failure[ImageSettingError]:
    return Failure(ImageSettingError(ImageSettingErrorKind.STORE_UNAVAILABLE, text))


@dataclass(frozen=True, slots=True)
class GetImageGenerationSettingRequest:
    pass


class GetImageGenerationSetting:
    """The active setting, or ``None`` while the admin has not saved one."""

    def __init__(self, reader: ImageGenerationSettingReader) -> None:
        self._reader = reader

    def apply(
        self, request: GetImageGenerationSettingRequest
    ) -> OperationResult[ImageGenerationSettingVersion | None, ImageSettingError]:
        try:
            return Success(self._reader.active())
        except ImageSettingStoreError:
            return _store_unavailable("Die Bildeinstellung konnte nicht gelesen werden.")


@dataclass(frozen=True, slots=True)
class ListImageGenerationSettingHistoryRequest:
    pass


class ListImageGenerationSettingHistory:
    def __init__(self, reader: ImageGenerationSettingReader) -> None:
        self._reader = reader

    def apply(
        self, request: ListImageGenerationSettingHistoryRequest
    ) -> OperationResult[tuple[ImageGenerationSettingVersion, ...], ImageSettingError]:
        try:
            return Success(self._reader.history())
        except ImageSettingStoreError:
            return _store_unavailable("Der Verlauf der Bildeinstellung konnte nicht gelesen werden.")


@dataclass(frozen=True, slots=True)
class UpdateImageGenerationSettingRequest:
    setting: ImageGenerationSetting
    editor: str


class UpdateImageGenerationSetting:
    """Check the setting against the catalog, then store it as the active version."""

    def __init__(
        self,
        catalog: ImageCatalogReader,
        reader: ImageGenerationSettingReader,
        writer: ImageGenerationSettingWriter,
        new_id: Callable[[], StableId],
        now: Callable[[], datetime],
    ) -> None:
        self._catalog = catalog
        self._reader = reader
        self._writer = writer
        self._new_id = new_id
        self._now = now

    def apply(
        self, request: UpdateImageGenerationSettingRequest
    ) -> OperationResult[ImageGenerationSettingVersion, ImageSettingError]:
        setting = normalize_image_generation_setting(request.setting)
        try:
            problems = validate_image_generation_setting(
                setting, self._catalog.list_models(), self._catalog.list_loras()
            )
            if problems:
                return Failure(ImageSettingError(problems[0].kind, problems[0].message))
            created = self._writer.append(
                NewImageGenerationSettingVersion(
                    self._new_id(), setting, self._now(), request.editor
                )
            )
        except (ImageCatalogStoreError, ImageSettingStoreError):
            return _store_unavailable("Die Bildeinstellung konnte nicht gespeichert werden.")
        return Success(created)


__all__ = [
    "GetImageGenerationSetting",
    "GetImageGenerationSettingRequest",
    "ListImageGenerationSettingHistory",
    "ListImageGenerationSettingHistoryRequest",
    "UpdateImageGenerationSetting",
    "UpdateImageGenerationSettingRequest",
]
