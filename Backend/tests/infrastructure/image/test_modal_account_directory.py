from __future__ import annotations

import pytest

from story_game.application.image_accounts import ImageAccount, ImageAccountDirectoryError
from story_game.infrastructure.configuration import (
    AppConfigurationError,
    ModalAccount,
    ModalCredentials,
)
from story_game.infrastructure.image import ModalImageAccountDirectory


def test_accounts_are_listed_without_address_and_token() -> None:
    directory = ModalImageAccountDirectory(
        lambda: (
            ModalAccount(
                "privat", "Privat", "https://privat.example", ModalCredentials("wk-1", "ws-2")
            ),
        )
    )

    assert directory.list_accounts() == (ImageAccount("privat", "Privat"),)


def test_accounts_are_read_anew_for_every_call() -> None:
    loaded: list[ModalAccount] = []
    directory = ModalImageAccountDirectory(lambda: tuple(loaded))
    assert directory.list_accounts() == ()

    loaded.append(ModalAccount("neu", "Neu", "https://neu.example", ModalCredentials("a", "b")))

    assert directory.list_accounts() == (ImageAccount("neu", "Neu"),)


def test_an_invalid_file_becomes_the_applications_own_error() -> None:
    def broken() -> tuple[ModalAccount, ...]:
        raise AppConfigurationError("accounts.privat.url fehlt")

    with pytest.raises(ImageAccountDirectoryError, match="accounts.privat.url fehlt"):
        ModalImageAccountDirectory(broken).list_accounts()
