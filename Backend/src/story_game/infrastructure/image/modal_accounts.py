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


__all__ = ["ModalImageAccountDirectory"]
