"""Values of the image accounts: which ones exist and which one is used."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


@dataclass(frozen=True, slots=True)
class ImageAccount:
    """One account at the image provider, without its address or token."""

    account_id: str
    label: str
    editable: bool = False
    """Entered by an admin, not set up in the server's file."""
    readable: bool = True
    """False when the stored access data cannot be decrypted any more."""


class ImageAccountCheck(StrEnum):
    """What the provider says about an account's access data."""

    VALID = "valid"
    REJECTED = "rejected"
    UNREACHABLE = "unreachable"


@dataclass(frozen=True, slots=True)
class ImageAccountDetails:
    """Entered values of an account; ``None`` keeps the stored one.

    Address and token stay out of ``repr`` so they never reach a log.
    """

    label: str
    url: str | None = field(default=None, repr=False)
    key: str | None = field(default=None, repr=False)
    secret: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class ImageAccountSelection:
    """The admin's choice, for all games."""

    account_id: str
    updated_at: datetime
    updated_by: str


@dataclass(frozen=True, slots=True)
class ImageAccountsView:
    """The configured accounts and the one that renders the next image.

    ``active_account_id`` can name an account that is no longer configured;
    then no image is made until another one is selected.
    """

    accounts: tuple[ImageAccount, ...]
    active_account_id: str | None
    selection: ImageAccountSelection | None
    can_edit: bool = False
    """Whether the server is set up to store entered accounts."""


@dataclass(frozen=True, slots=True)
class ImageAccountSaved:
    """A created or changed account, the accounts after it, and its check."""

    account_id: str
    view: ImageAccountsView
    check: ImageAccountCheck


def active_account_id(
    accounts: Sequence[ImageAccount], selection: ImageAccountSelection | None
) -> str | None:
    """The selected account, or the first configured one when none was selected.

    A selection counts even when its account is gone: switching to another
    account on its own would cause costs where nobody expects them.
    """
    if selection is not None:
        return selection.account_id
    return accounts[0].account_id if accounts else None


__all__ = [
    "ImageAccount",
    "ImageAccountCheck",
    "ImageAccountDetails",
    "ImageAccountSaved",
    "ImageAccountSelection",
    "ImageAccountsView",
    "active_account_id",
]
