"""Narrow ports owned by login and session."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from .models import LoginAttempt, LoginSession, ProvenLogin


class LoginRejectedError(Exception):
    """The provider's answer is missing, wrong, or not trustworthy; the message is safe to log."""


class IdentityProviderUnavailableError(Exception):
    """The provider cannot be reached or does not answer properly."""


class AuthenticationStoreError(Exception):
    """Login attempts or sessions cannot be read or written."""


class IdentityProvider(Protocol):
    def login_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        """Where the browser signs in."""
        ...

    def redeem(self, *, code: str, nonce: str, code_verifier: str) -> ProvenLogin:
        """Exchange the code of a finished login for the proven identity."""
        ...

    def logout_url(self, logout_hint: str) -> str:
        """Where the browser ends the provider's own session."""
        ...


class LoginAttemptStore(Protocol):
    def add_attempt(self, attempt: LoginAttempt) -> None: ...

    def take_attempt(self, state: str) -> LoginAttempt | None:
        """Return and delete the attempt in one step, so it works only once."""
        ...

    def remove_expired_attempts(self, now: datetime) -> None: ...


class SessionStore(Protocol):
    def add_session(self, session: LoginSession) -> None: ...

    def load_session(self, key: str) -> LoginSession | None: ...

    def mark_session_used(self, key: str, used_at: datetime) -> None:
        """Never brings a deleted session back."""
        ...

    def remove_session(self, key: str) -> LoginSession | None:
        """Delete the session and return it; ``None`` when there was none."""
        ...

    def remove_expired_sessions(self, now: datetime, unused_since: datetime) -> None: ...


__all__ = [
    "AuthenticationStoreError",
    "IdentityProvider",
    "IdentityProviderUnavailableError",
    "LoginAttemptStore",
    "LoginRejectedError",
    "SessionStore",
]
