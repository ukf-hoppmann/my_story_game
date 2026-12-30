"""In-memory stand-ins for the image accounts, shared by several tests."""

from __future__ import annotations

from story_game.application.image_accounts import (
    ImageAccount,
    ImageAccountCheck,
    ImageAccountDirectoryError,
    ImageAccountSelection,
    ImageAccountStoreError,
)

PRIVATE = ImageAccount("privat", "Privat")
STUDIO = ImageAccount("studio", "Studio")


class InMemoryImageAccountDirectory:
    def __init__(self, *accounts: ImageAccount) -> None:
        self.accounts = accounts
        self.fail_with: ImageAccountDirectoryError | None = None

    def list_accounts(self) -> tuple[ImageAccount, ...]:
        if self.fail_with is not None:
            raise self.fail_with
        return self.accounts


class InMemoryImageAccountSelectionStore:
    """Reader and writer in one: holds at most one stored selection."""

    def __init__(self, stored: ImageAccountSelection | None = None) -> None:
        self.stored = stored
        self.fail_with: ImageAccountStoreError | None = None

    def load(self) -> ImageAccountSelection | None:
        self._maybe_fail()
        return self.stored

    def save(self, selection: ImageAccountSelection) -> ImageAccountSelection:
        self._maybe_fail()
        self.stored = selection
        return selection

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with


class FixedProbe:
    def __init__(self) -> None:
        self.answer = ImageAccountCheck.VALID

    def check(self, account_id: str) -> ImageAccountCheck:
        return self.answer


class InMemorySealedRows:
    def __init__(self) -> None:
        self.rows: dict[str, tuple[str, bytes]] = {}

    def list_rows(self) -> tuple[tuple[str, str, bytes], ...]:
        return tuple((key, label, sealed) for key, (label, sealed) in self.rows.items())

    def insert(self, account_id: str, label: str, sealed: bytes) -> None:
        self.rows[account_id] = (label, sealed)

    replace = insert
