"""Failures shared by the image-account operations."""

from __future__ import annotations

from story_game.application.contracts import Failure

from .errors import ImageAccountError, ImageAccountErrorKind
from .ports import ImageAccountDirectoryError


def accounts_unreadable(error: ImageAccountDirectoryError) -> Failure[ImageAccountError]:
    return Failure(
        ImageAccountError(
            ImageAccountErrorKind.ACCOUNTS_UNREADABLE,
            f"Die Konten für Szenenbilder konnten nicht gelesen werden: {error}",
        )
    )


def store_unavailable() -> Failure[ImageAccountError]:
    return Failure(
        ImageAccountError(
            ImageAccountErrorKind.STORE_UNAVAILABLE,
            "Das Konto für Szenenbilder konnte nicht gelesen oder gespeichert werden.",
        )
    )
