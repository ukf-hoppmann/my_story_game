"""Narrow ports owned by the image accounts."""

from __future__ import annotations

from typing import Protocol

from .models import (
    ImageAccount,
    ImageAccountCheck,
    ImageAccountDetails,
    ImageAccountSelection,
)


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


class ImageAccountKeyMissingError(Exception):
    """The server has no key to encrypt entered access data with."""


class ImageAccountUnreadableError(Exception):
    """The stored access data cannot be decrypted, so nothing of it can be kept."""


class ImageAccountVault(Protocol):
    """Keeps the access data of entered accounts; never hands it back."""

    def is_ready(self) -> bool: ...

    def create(self, account_id: str, details: ImageAccountDetails) -> None:
        """Store a new account; all details are given."""
        ...

    def update(self, account_id: str, details: ImageAccountDetails) -> bool:
        """Change an entered account; ``False`` when there is none with this id."""
        ...


class ImageAccountImporter(Protocol):
    """Takes accounts of the server's file over into the entered ones."""

    def import_new(self) -> tuple[str, ...]:
        """Store those not stored yet and return their ids."""
        ...


class ImageAccountProbe(Protocol):
    def check(self, account_id: str) -> ImageAccountCheck:
        """Ask the provider whether it accepts the token of a configured account."""
        ...


__all__ = [
    "ImageAccountImporter",
    "ImageAccountKeyMissingError",
    "ImageAccountProbe",
    "ImageAccountUnreadableError",
    "ImageAccountVault",
    "ImageAccountDirectory",
    "ImageAccountDirectoryError",
    "ImageAccountSelectionReader",
    "ImageAccountSelectionWriter",
    "ImageAccountStoreError",
]
