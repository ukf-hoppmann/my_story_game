"""Read the image accounts and select the one that renders new images."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from story_game.application.contracts import Failure, OperationResult, Success

from .editing import CheckImageAccount, CreateImageAccount, UpdateImageAccount
from .errors import ImageAccountError, ImageAccountErrorKind
from .failures import accounts_unreadable, store_unavailable
from .models import ImageAccountSelection, ImageAccountsView, active_account_id
from .ports import (
    ImageAccountDirectory,
    ImageAccountDirectoryError,
    ImageAccountSelectionReader,
    ImageAccountSelectionWriter,
    ImageAccountStoreError,
)


@dataclass(frozen=True, slots=True)
class GetImageAccountsRequest:
    pass


class GetImageAccounts:
    """The configured accounts and the one in force."""

    def __init__(
        self,
        directory: ImageAccountDirectory,
        selections: ImageAccountSelectionReader,
        can_edit: Callable[[], bool] = lambda: False,
    ) -> None:
        self._directory = directory
        self._selections = selections
        self._can_edit = can_edit

    def apply(
        self, request: GetImageAccountsRequest
    ) -> OperationResult[ImageAccountsView, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
            selection = self._selections.load()
        except ImageAccountDirectoryError as error:
            return accounts_unreadable(error)
        except ImageAccountStoreError:
            return store_unavailable()
        return Success(
            ImageAccountsView(
                accounts,
                active_account_id(accounts, selection),
                selection,
                self._can_edit(),
            )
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
        can_edit: Callable[[], bool] = lambda: False,
    ) -> None:
        self._directory = directory
        self._selections = selections
        self._now = now
        self._can_edit = can_edit

    def apply(
        self, request: SelectImageAccountRequest
    ) -> OperationResult[ImageAccountsView, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
        except ImageAccountDirectoryError as error:
            return accounts_unreadable(error)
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
            return store_unavailable()
        return Success(
            ImageAccountsView(
                accounts,
                active_account_id(accounts, selection),
                selection,
                self._can_edit(),
            )
        )


@dataclass(frozen=True, slots=True)
class ImageAccountOperations:
    get: GetImageAccounts
    select: SelectImageAccount
    create: CreateImageAccount
    update: UpdateImageAccount
    check: CheckImageAccount


__all__ = [
    "GetImageAccounts",
    "GetImageAccountsRequest",
    "ImageAccountOperations",
    "SelectImageAccount",
    "SelectImageAccountRequest",
]
