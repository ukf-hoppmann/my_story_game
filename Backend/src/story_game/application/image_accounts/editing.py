"""Create, change, and check the accounts an admin enters."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlparse

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import ImageAccountError, ImageAccountErrorKind
from .failures import accounts_unreadable, store_unavailable
from .models import (
    ImageAccountCheck,
    ImageAccountDetails,
    ImageAccountSaved,
    ImageAccountsView,
    active_account_id,
)
from .ports import (
    ImageAccountDirectory,
    ImageAccountDirectoryError,
    ImageAccountKeyMissingError,
    ImageAccountProbe,
    ImageAccountSelectionReader,
    ImageAccountStoreError,
    ImageAccountUnreadableError,
    ImageAccountVault,
)

_MAX_LABEL_LENGTH = 100


def _failure(kind: ImageAccountErrorKind, message: str) -> Failure[ImageAccountError]:
    return Failure(ImageAccountError(kind, message))


def _invalid(message: str) -> Failure[ImageAccountError]:
    return _failure(ImageAccountErrorKind.INVALID_ACCOUNT, message)


def _key_missing() -> Failure[ImageAccountError]:
    return _failure(
        ImageAccountErrorKind.KEY_MISSING,
        "Auf dem Server fehlt der Schlüssel zum Verschlüsseln "
        "(./story-starter upgrade legt ihn an).",
    )


def _unknown() -> Failure[ImageAccountError]:
    return _failure(
        ImageAccountErrorKind.UNKNOWN_ACCOUNT,
        "Dieses Konto gibt es nicht oder es lässt sich hier nicht ändern.",
    )


def _cleaned(details: ImageAccountDetails) -> ImageAccountDetails:
    """Trimmed values; an empty field counts as not entered."""

    def clean(value: str | None) -> str | None:
        return (value or "").strip() or None

    url = clean(details.url)
    return ImageAccountDetails(
        details.label.strip(),
        None if url is None else url.rstrip("/"),
        clean(details.key),
        clean(details.secret),
    )


def _problem(details: ImageAccountDetails) -> str | None:
    """What is wrong with cleaned details; the message never repeats a value."""
    if not details.label or len(details.label) > _MAX_LABEL_LENGTH:
        return f"Der Name braucht 1 bis {_MAX_LABEL_LENGTH} Zeichen."
    if details.url is not None:
        parsed = urlparse(details.url)
        if parsed.scheme != "https" or not parsed.netloc:
            return "Die Adresse muss eine HTTPS-Adresse sein."
    for value in (details.key, details.secret):
        if value is not None and any(character.isspace() for character in value):
            return "Key und Secret dürfen keine Leerzeichen enthalten."
    return None


class _SavedAccount:
    """What follows a successful write: the accounts anew and the check."""

    def __init__(
        self,
        directory: ImageAccountDirectory,
        selections: ImageAccountSelectionReader,
        probe: ImageAccountProbe,
    ) -> None:
        self._directory = directory
        self._selections = selections
        self._probe = probe

    def result(
        self, account_id: str
    ) -> OperationResult[ImageAccountSaved, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
            selection = self._selections.load()
        except ImageAccountDirectoryError as error:
            return accounts_unreadable(error)
        except ImageAccountStoreError:
            return store_unavailable()
        view = ImageAccountsView(
            accounts, active_account_id(accounts, selection), selection, True
        )
        return Success(ImageAccountSaved(account_id, view, self._probe.check(account_id)))


@dataclass(frozen=True, slots=True)
class CreateImageAccountRequest:
    details: ImageAccountDetails


class CreateImageAccount:
    """Store a new account and check its token; a rejected token is stored too."""

    def __init__(
        self,
        vault: ImageAccountVault,
        directory: ImageAccountDirectory,
        selections: ImageAccountSelectionReader,
        probe: ImageAccountProbe,
        new_id: Callable[[], str],
    ) -> None:
        self._vault = vault
        self._saved = _SavedAccount(directory, selections, probe)
        self._new_id = new_id

    def apply(
        self, request: CreateImageAccountRequest
    ) -> OperationResult[ImageAccountSaved, ImageAccountError]:
        details = _cleaned(request.details)
        if details.url is None or details.key is None or details.secret is None:
            return _invalid("Name, Adresse, Key und Secret sind nötig.")
        problem = _problem(details)
        if problem is not None:
            return _invalid(problem)
        account_id = self._new_id()
        try:
            self._vault.create(account_id, details)
        except ImageAccountKeyMissingError:
            return _key_missing()
        except ImageAccountStoreError:
            return store_unavailable()
        return self._saved.result(account_id)


@dataclass(frozen=True, slots=True)
class UpdateImageAccountRequest:
    account_id: str
    details: ImageAccountDetails


class UpdateImageAccount:
    """Change an entered account and check its token; empty fields stay as stored."""

    def __init__(
        self,
        vault: ImageAccountVault,
        directory: ImageAccountDirectory,
        selections: ImageAccountSelectionReader,
        probe: ImageAccountProbe,
    ) -> None:
        self._vault = vault
        self._saved = _SavedAccount(directory, selections, probe)

    def apply(
        self, request: UpdateImageAccountRequest
    ) -> OperationResult[ImageAccountSaved, ImageAccountError]:
        details = _cleaned(request.details)
        problem = _problem(details)
        if problem is not None:
            return _invalid(problem)
        if details.url is not None and (details.key is None or details.secret is None):
            # Otherwise the stored token would be sent to a new address.
            return _invalid("Zu einer neuen Adresse gehören Key und Secret.")
        try:
            found = self._vault.update(request.account_id, details)
        except ImageAccountKeyMissingError:
            return _key_missing()
        except ImageAccountUnreadableError:
            return _invalid(
                "Die gespeicherten Zugangsdaten sind nicht mehr lesbar. "
                "Bitte Adresse, Key und Secret neu eingeben."
            )
        except ImageAccountStoreError:
            return store_unavailable()
        if not found:
            return _unknown()
        return self._saved.result(request.account_id)


@dataclass(frozen=True, slots=True)
class CheckImageAccountRequest:
    account_id: str


class CheckImageAccount:
    """Ask the provider whether it accepts a configured account's token."""

    def __init__(self, directory: ImageAccountDirectory, probe: ImageAccountProbe) -> None:
        self._directory = directory
        self._probe = probe

    def apply(
        self, request: CheckImageAccountRequest
    ) -> OperationResult[ImageAccountCheck, ImageAccountError]:
        try:
            accounts = self._directory.list_accounts()
        except ImageAccountDirectoryError as error:
            return accounts_unreadable(error)
        if request.account_id not in {account.account_id for account in accounts}:
            return _failure(
                ImageAccountErrorKind.UNKNOWN_ACCOUNT,
                "Dieses Konto ist auf dem Server nicht eingerichtet.",
            )
        return Success(self._probe.check(request.account_id))


__all__ = [
    "CheckImageAccount",
    "CheckImageAccountRequest",
    "CreateImageAccount",
    "CreateImageAccountRequest",
    "UpdateImageAccount",
    "UpdateImageAccountRequest",
]
