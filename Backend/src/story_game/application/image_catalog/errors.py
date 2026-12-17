"""Expected failures of the image catalog."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .setting_rules import ImageSettingErrorKind


class ImageCatalogErrorKind(StrEnum):
    INVALID_DOCUMENT = "invalid_document"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class ImageCatalogError:
    kind: ImageCatalogErrorKind
    message: str

    def __post_init__(self) -> None:
        message = self.message.strip()
        if not message:
            raise ValueError("Fehlermeldungen dürfen nicht leer sein")
        object.__setattr__(self, "message", message)


@dataclass(frozen=True, slots=True)
class ImageSettingError:
    kind: ImageSettingErrorKind
    message: str

    def __post_init__(self) -> None:
        message = self.message.strip()
        if not message:
            raise ValueError("Fehlermeldungen dürfen nicht leer sein")
        object.__setattr__(self, "message", message)


__all__ = ["ImageCatalogError", "ImageCatalogErrorKind", "ImageSettingError"]
