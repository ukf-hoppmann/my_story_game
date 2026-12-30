"""Take the accounts of the server's file over, so they can be changed here."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import ImageAccountError, ImageAccountErrorKind
from .failures import accounts_unreadable, store_unavailable
from .ports import (
    ImageAccountDirectoryError,
    ImageAccountImporter,
    ImageAccountKeyMissingError,
    ImageAccountStoreError,
)


@dataclass(frozen=True, slots=True)
class ImportFileImageAccountsRequest:
    pass


@dataclass(frozen=True, slots=True)
class ImportedImageAccounts:
    account_ids: tuple[str, ...]


class ImportFileImageAccounts:
    """Store the file's accounts that are not stored yet; stored ones stay."""

    def __init__(self, importer: ImageAccountImporter) -> None:
        self._importer = importer

    def apply(
        self, request: ImportFileImageAccountsRequest
    ) -> OperationResult[ImportedImageAccounts, ImageAccountError]:
        try:
            return Success(ImportedImageAccounts(self._importer.import_new()))
        except ImageAccountDirectoryError as error:
            return accounts_unreadable(error)
        except ImageAccountKeyMissingError:
            return Failure(
                ImageAccountError(
                    ImageAccountErrorKind.KEY_MISSING,
                    "Ohne Schlüssel werden keine Konten übernommen.",
                )
            )
        except ImageAccountStoreError:
            return store_unavailable()


__all__ = [
    "ImportFileImageAccounts",
    "ImportFileImageAccountsRequest",
    "ImportedImageAccounts",
]
