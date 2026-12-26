from __future__ import annotations

from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.image_accounts import (
    GetImageAccounts,
    GetImageAccountsRequest,
    ImageAccountDirectoryError,
    ImageAccountErrorKind,
    ImageAccountSelection,
    ImageAccountsView,
    ImageAccountStoreError,
    SelectImageAccount,
    SelectImageAccountRequest,
)
from tests.application.image_account_double import (
    PRIVATE,
    STUDIO,
    InMemoryImageAccountDirectory,
    InMemoryImageAccountSelectionStore,
)

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)


def _get(directory, store):  # type: ignore[no-untyped-def]
    return GetImageAccounts(directory, store).apply(GetImageAccountsRequest())


def _select(directory, store, account_id: str):  # type: ignore[no-untyped-def]
    return SelectImageAccount(directory, store, now=lambda: NOW).apply(
        SelectImageAccountRequest(account_id, "testadmin")
    )


def test_without_a_selection_the_first_account_is_active() -> None:
    directory = InMemoryImageAccountDirectory(PRIVATE, STUDIO)

    result = _get(directory, InMemoryImageAccountSelectionStore())

    assert result == Success(ImageAccountsView((PRIVATE, STUDIO), "privat", None))


def test_without_any_account_none_is_active() -> None:
    result = _get(InMemoryImageAccountDirectory(), InMemoryImageAccountSelectionStore())

    assert result == Success(ImageAccountsView((), None, None))


def test_selecting_an_account_stores_it_with_editor_and_time() -> None:
    directory = InMemoryImageAccountDirectory(PRIVATE, STUDIO)
    store = InMemoryImageAccountSelectionStore()

    result = _select(directory, store, "studio")

    selection = ImageAccountSelection("studio", NOW, "testadmin")
    expected = Success(ImageAccountsView((PRIVATE, STUDIO), "studio", selection))
    assert result == expected
    assert store.stored == selection
    assert _get(directory, store) == expected


def test_a_selected_account_that_is_gone_stays_active_instead_of_moving_to_another() -> None:
    store = InMemoryImageAccountSelectionStore(ImageAccountSelection("weg", NOW, "testadmin"))

    result = _get(InMemoryImageAccountDirectory(PRIVATE), store)

    assert isinstance(result, Success)
    assert result.data.active_account_id == "weg"


@pytest.mark.parametrize("account_id", ["", "unbekannt", "Privat"])
def test_an_unknown_account_is_refused_and_not_stored(account_id: str) -> None:
    store = InMemoryImageAccountSelectionStore()

    result = _select(InMemoryImageAccountDirectory(PRIVATE), store, account_id)

    assert isinstance(result, Failure)
    assert result.error.kind is ImageAccountErrorKind.UNKNOWN_ACCOUNT
    assert store.stored is None


def test_unreadable_accounts_become_a_typed_failure_with_the_reason() -> None:
    directory = InMemoryImageAccountDirectory(PRIVATE)
    directory.fail_with = ImageAccountDirectoryError("accounts.privat.url fehlt")
    store = InMemoryImageAccountSelectionStore()

    for result in (_get(directory, store), _select(directory, store, "privat")):
        assert isinstance(result, Failure)
        assert result.error.kind is ImageAccountErrorKind.ACCOUNTS_UNREADABLE
        assert "accounts.privat.url fehlt" in result.error.message


def test_a_store_failure_becomes_a_typed_failure() -> None:
    directory = InMemoryImageAccountDirectory(PRIVATE)
    store = InMemoryImageAccountSelectionStore()
    store.fail_with = ImageAccountStoreError("kaputt")

    for result in (_get(directory, store), _select(directory, store, "privat")):
        assert isinstance(result, Failure)
        assert result.error.kind is ImageAccountErrorKind.STORE_UNAVAILABLE
