"""Expected failures of the image accounts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ImageAccountErrorKind(StrEnum):
    UNKNOWN_ACCOUNT = "unknown_account"
    ACCOUNTS_UNREADABLE = "accounts_unreadable"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class ImageAccountError:
    kind: ImageAccountErrorKind
    message: str


__all__ = ["ImageAccountError", "ImageAccountErrorKind"]
