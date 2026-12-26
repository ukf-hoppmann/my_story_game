"""Narrow ports owned by the image accounts."""

from __future__ import annotations

from typing import Protocol

from .models import ImageAccount, ImageAccountSelection


class ImageAccountDirectoryError(Exception):
    """The configured accounts cannot be read; the message names the reason, never a token."""


class ImageAccountStoreError(Exception):
    """The stored selection cannot be read or written."""


class ImageAccountDirectory(Protocol):
    def list_accounts(self) -> tuple[ImageAccount, ...]:
        """The accounts configured right now, in their configured order."""
        ...


class ImageAccountSelectionReader(Protocol):
    def load(self) -> ImageAccountSelection | None:
        """The stored selection, or ``None`` when none was ever saved."""
        ...


class ImageAccountSelectionWriter(Protocol):
    def save(self, selection: ImageAccountSelection) -> ImageAccountSelection: ...


__all__ = [
    "ImageAccountDirectory",
    "ImageAccountDirectoryError",
    "ImageAccountSelectionReader",
    "ImageAccountSelectionWriter",
    "ImageAccountStoreError",
]
