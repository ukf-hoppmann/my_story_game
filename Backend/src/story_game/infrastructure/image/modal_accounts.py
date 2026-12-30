"""The Modal accounts as the application sees them (``ImageAccountDirectory``)."""

from __future__ import annotations

from collections.abc import Callable

from story_game.application.image_accounts import (
    ImageAccount,
    ImageAccountDirectory,
    ImageAccountDirectoryError,
)
from story_game.infrastructure.configuration import AppConfigurationError, ModalAccount


class ModalImageAccountDirectory(ImageAccountDirectory):
    """Reads the accounts per call, so a new one shows up without a restart.

    Only id and label leave this adapter; address and token stay inside the
    infrastructure layer.
    """

    def __init__(self, load_accounts: Callable[[], tuple[ModalAccount, ...]]) -> None:
        self._load_accounts = load_accounts

    def list_accounts(self) -> tuple[ImageAccount, ...]:
        try:
            accounts = self._load_accounts()
        except AppConfigurationError as error:
            raise ImageAccountDirectoryError(str(error)) from error
        return tuple(
            ImageAccount(account.account_id, account.label, account.editable, account.readable)
            for account in accounts
        )


def merge_accounts(
    file: tuple[ModalAccount, ...], stored: tuple[ModalAccount, ...]
) -> tuple[ModalAccount, ...]:
    """Each account once: the stored one replaces the file's at its place."""
    remaining = {account.account_id: account for account in stored}
    merged = [remaining.pop(account.account_id, account) for account in file]
    return (*merged, *remaining.values())


__all__ = ["ModalImageAccountDirectory", "merge_accounts"]
