"""Accounts of the server's file are taken over into the database once."""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from story_game.application import Failure, Success
from story_game.application.image_accounts import (
    ImageAccountErrorKind,
    ImportFileImageAccounts,
    ImportFileImageAccountsRequest,
)
from story_game.infrastructure.configuration import (
    AppConfigurationError,
    ModalAccount,
    ModalCredentials,
)
from story_game.infrastructure.image import (
    ModalAccountVault,
    ModalFileAccountImport,
    merge_accounts,
)
from tests.application.image_account_double import InMemorySealedRows

KEY = Fernet.generate_key().decode()


def account(account_id: str, label: str, url: str = "https://a.example") -> ModalAccount:
    return ModalAccount(account_id, label, url, ModalCredentials("wk-1", "ws-2"))


FILE = (account("standard", "Standard"), account("studio", "Studio"))


def operation(
    vault: ModalAccountVault, file: tuple[ModalAccount, ...] = FILE
) -> ImportFileImageAccounts:
    return ImportFileImageAccounts(ModalFileAccountImport(lambda: file, vault))


def test_file_accounts_keep_their_id_and_become_editable() -> None:
    rows = InMemorySealedRows()
    vault = ModalAccountVault(rows, lambda: KEY)

    result = operation(vault).apply(ImportFileImageAccountsRequest())

    assert isinstance(result, Success)
    assert result.data.account_ids == ("standard", "studio")
    stored = vault.load_accounts()
    assert [(a.account_id, a.label, a.url, a.editable) for a in stored] == [
        ("standard", "Standard", "https://a.example", True),
        ("studio", "Studio", "https://a.example", True),
    ]
    assert stored[0].credentials == ModalCredentials("wk-1", "ws-2")
    assert all(b"wk-1" not in sealed for _, sealed in rows.rows.values())


def test_a_second_start_changes_nothing_and_takes_only_new_accounts() -> None:
    rows = InMemorySealedRows()
    vault = ModalAccountVault(rows, lambda: KEY)
    operation(vault).apply(ImportFileImageAccountsRequest())
    before = dict(rows.rows)

    changed = (account("studio", "Anders"), account("neu", "Neu"))
    result = operation(vault, changed).apply(ImportFileImageAccountsRequest())

    assert isinstance(result, Success)
    assert result.data.account_ids == ("neu",)
    assert {key: rows.rows[key] for key in before} == before


def test_without_a_key_nothing_is_taken_over() -> None:
    rows = InMemorySealedRows()

    result = operation(ModalAccountVault(rows, lambda: None)).apply(
        ImportFileImageAccountsRequest()
    )

    assert isinstance(result, Failure)
    assert result.error.kind is ImageAccountErrorKind.KEY_MISSING
    assert rows.rows == {}


def test_a_broken_file_is_a_typed_failure() -> None:
    def broken() -> tuple[ModalAccount, ...]:
        raise AppConfigurationError("accounts.studio.url fehlt")

    vault = ModalAccountVault(InMemorySealedRows(), lambda: KEY)

    result = ImportFileImageAccounts(ModalFileAccountImport(broken, vault)).apply(
        ImportFileImageAccountsRequest()
    )

    assert isinstance(result, Failure)
    assert result.error.kind is ImageAccountErrorKind.ACCOUNTS_UNREADABLE


def test_a_key_written_after_the_start_counts_at_once() -> None:
    keys: list[str] = []
    vault = ModalAccountVault(InMemorySealedRows(), lambda: keys[0] if keys else None)
    assert not vault.is_ready()

    keys.append(KEY)

    assert vault.is_ready()


def test_each_account_is_listed_once_and_the_stored_one_wins() -> None:
    stored = (account("studio", "Gespeichert"), account("ui-1", "Neu"))

    merged = merge_accounts(FILE, stored)

    assert [(a.account_id, a.label) for a in merged] == [
        ("standard", "Standard"),
        ("studio", "Gespeichert"),
        ("ui-1", "Neu"),
    ]
