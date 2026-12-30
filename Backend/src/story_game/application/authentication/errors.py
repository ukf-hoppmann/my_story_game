"""Typed failures of login and session."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class AuthenticationErrorKind(StrEnum):
    NOT_SIGNED_IN = "not_signed_in"
    LOGIN_REJECTED = "login_rejected"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class AuthenticationError:
    kind: AuthenticationErrorKind
    message: str
    """Never holds a session id, code, token, or secret."""


__all__ = ["AuthenticationError", "AuthenticationErrorKind"]
