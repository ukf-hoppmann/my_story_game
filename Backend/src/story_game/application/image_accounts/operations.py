"""Read the image accounts and select the one that renders new images."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import ImageAccountError, ImageAccountErrorKind
from .models import ImageAccountSelection, ImageAccountsView, active_account_id
from .ports import (
    ImageAccountDirectory,
    ImageAccountDirectoryError,
    ImageAccountSelectionReader,
    ImageAccountSelectionWriter,
    ImageAccountStoreError,
)


def _accounts_unreadable(error: ImageAccountDirectoryError) -> Failure[ImageAccountError]:
    return Failure(
        ImageAccountError(
            ImageAccountErrorKind.ACCOUNTS_UNREADABLE,
            f"Die Konten für Szenenbilder konnten nicht gelesen werden: {error}",
        )
    )


def _store_unavailable() -> Failure[ImageAccountError]:
    return Failure(
        ImageAccountError(
            ImageAccountErrorKind.STORE_UNAVAILABLE,
            "Das Konto für Szenenbilder konnte nicht gelesen oder gespeichert werden.",
        )
    )


@dataclass(frozen=True, slots=True)
class GetImageAccountsRequest:
    pass


class GetImageAccounts:
    """The configured accounts and the one in force."""

    def __init__(
        self, directory: ImageAccountDirectory, selections: ImageAccountSelectionReader
    ) -> None:
        self._directory = directory
        self._selections = selections

    def apply(
        self, request: GetImageAccountsRequest
    ) -> OperationResult[ImageAccountsView, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
            selection = self._selections.load()
        except ImageAccountDirectoryError as error:
            return _accounts_unreadable(error)
        except ImageAccountStoreError:
            return _store_unavailable()
        return Success(
            ImageAccountsView(accounts, active_account_id(accounts, selection), selection)
        )


@dataclass(frozen=True, slots=True)
class SelectImageAccountRequest:
    account_id: str
    edited_by: str


class SelectImageAccount:
    """Store a configured account as the one for all new images."""

    def __init__(
        self,
        directory: ImageAccountDirectory,
        selections: ImageAccountSelectionWriter,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._directory = directory
        self._selections = selections
        self._now = now

    def apply(
        self, request: SelectImageAccountRequest
    ) -> OperationResult[ImageAccountsView, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
        except ImageAccountDirectoryError as error:
            return _accounts_unreadable(error)
        if request.account_id not in {account.account_id for account in accounts}:
            return Failure(
                ImageAccountError(
                    ImageAccountErrorKind.UNKNOWN_ACCOUNT,
                    "Dieses Konto ist auf dem Server nicht eingerichtet.",
                )
            )
        try:
            selection = self._selections.save(
                ImageAccountSelection(request.account_id, self._now(), request.edited_by)
            )
        except ImageAccountStoreError:
            return _store_unavailable()
        return Success(
            ImageAccountsView(accounts, active_account_id(accounts, selection), selection)
        )


@dataclass(frozen=True, slots=True)
class ImageAccountOperations:
    get: GetImageAccounts
    select: SelectImageAccount


__all__ = [
    "GetImageAccounts",
    "GetImageAccountsRequest",
    "ImageAccountOperations",
    "SelectImageAccount",
    "SelectImageAccountRequest",
]
