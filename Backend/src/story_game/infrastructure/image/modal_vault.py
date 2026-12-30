"""Accounts entered by an admin: address and token encrypted in the database.

The key (a Fernet key) comes from the server's secrets file and is read per
call; without it nothing can be stored or read.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Protocol

from cryptography.fernet import Fernet, InvalidToken

from story_game.application.image_accounts import (
    ImageAccountDetails,
    ImageAccountKeyMissingError,
    ImageAccountStoreError,
    ImageAccountUnreadableError,
    ImageAccountVault,
)
from story_game.infrastructure.configuration import (
    AppConfigurationError,
    ModalAccount,
    ModalCredentials,
)


class SealedAccountRows(Protocol):
    def list_rows(self) -> tuple[tuple[str, str, bytes], ...]:
        """``(account_id, label, sealed)`` in the order of creation."""
        ...

    def insert(self, account_id: str, label: str, sealed: bytes) -> None: ...

    def replace(self, account_id: str, label: str, sealed: bytes) -> None: ...


class ModalAccountVault(ImageAccountVault):
    def __init__(
        self, rows: SealedAccountRows, load_key: Callable[[], str | None]
    ) -> None:
        self._rows = rows
        self._load_key = load_key

    def is_ready(self) -> bool:
        return self._cipher() is not None

    def stored_ids(self) -> frozenset[str]:
        return frozenset(row[0] for row in self._rows.list_rows())

    def create(self, account_id: str, details: ImageAccountDetails) -> None:
        self._rows.insert(account_id, details.label, self._seal(_values(details)))

    def update(self, account_id: str, details: ImageAccountDetails) -> bool:
        if self._cipher() is None:
            raise ImageAccountKeyMissingError
        stored = next((row for row in self._rows.list_rows() if row[0] == account_id), None)
        if stored is None:
            return False
        entered = _values(details)
        if len(entered) < 3:
            opened = self._open(stored[2])
            if opened is None:
                raise ImageAccountUnreadableError
            entered = opened | entered
        self._rows.replace(account_id, details.label, self._seal(entered))
        return True

    def load_accounts(self) -> tuple[ModalAccount, ...]:
        """The entered accounts; one that cannot be decrypted is marked unreadable."""
        try:
            rows = self._rows.list_rows()
        except ImageAccountStoreError as error:
            raise AppConfigurationError(str(error)) from error
        accounts = []
        for account_id, label, sealed in rows:
            values = self._open(sealed)
            readable = values is not None
            values = values or {"url": "", "key": "", "secret": ""}
            accounts.append(
                ModalAccount(
                    account_id,
                    label,
                    values["url"],
                    ModalCredentials(values["key"], values["secret"]),
                    editable=True,
                    readable=readable,
                )
            )
        return tuple(accounts)

    def _cipher(self) -> Fernet | None:
        try:
            key = self._load_key()
            return Fernet(key.strip()) if key else None
        except (AppConfigurationError, ValueError):
            # A broken file is reported where its accounts are read.
            return None

    def _seal(self, values: dict[str, str]) -> bytes:
        cipher = self._cipher()
        if cipher is None:
            raise ImageAccountKeyMissingError
        return cipher.encrypt(json.dumps(values).encode())

    def _open(self, sealed: bytes) -> dict[str, str] | None:
        cipher = self._cipher()
        if cipher is None:
            return None
        try:
            return json.loads(cipher.decrypt(sealed))
        except InvalidToken:
            return None


def _values(details: ImageAccountDetails) -> dict[str, str]:
    """The entered ones among the encrypted values."""
    values = {"url": details.url, "key": details.key, "secret": details.secret}
    return {name: value for name, value in values.items() if value is not None}


__all__ = ["ModalAccountVault", "SealedAccountRows"]
