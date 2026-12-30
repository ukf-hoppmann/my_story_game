"""Takes the accounts of the server's file over into the database."""

from __future__ import annotations

from collections.abc import Callable

from story_game.application.image_accounts import (
    ImageAccountDetails,
    ImageAccountDirectoryError,
    ImageAccountImporter,
    ImageAccountKeyMissingError,
)
from story_game.infrastructure.configuration import AppConfigurationError, ModalAccount

from .modal_vault import ModalAccountVault


class ModalFileAccountImport(ImageAccountImporter):
    def __init__(
        self,
        load_file_accounts: Callable[[], tuple[ModalAccount, ...]],
        vault: ModalAccountVault,
    ) -> None:
        self._load_file_accounts = load_file_accounts
        self._vault = vault

    def import_new(self) -> tuple[str, ...]:
        try:
            accounts = self._load_file_accounts()
        except AppConfigurationError as error:
            raise ImageAccountDirectoryError(str(error)) from error
        stored = self._vault.stored_ids()
        new = tuple(a for a in accounts if a.account_id not in stored)
        if new and not self._vault.is_ready():
            raise ImageAccountKeyMissingError
        for account in new:
            self._vault.create(
                account.account_id,
                ImageAccountDetails(
                    account.label,
                    account.url,
                    account.credentials.key,
                    account.credentials.secret,
                ),
            )
        return tuple(account.account_id for account in new)


__all__ = ["ModalFileAccountImport"]
