"""Narrow ports owned by login and session."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from .models import LoginAttempt, LoginHandover, LoginSession, ProvenLogin


class LoginRejectedError(Exception):
    """The provider's answer is missing, wrong, or not trustworthy; the message is safe to log."""


class IdentityProviderUnavailableError(Exception):
    """The provider cannot be reached or does not answer properly."""


class AuthenticationStoreError(Exception):
    """Login attempts, handovers or sessions cannot be read or written."""


class IdentityProvider(Protocol):
    def login_url(
        self, *, state: str, nonce: str, code_verifier: str, ask_credentials: bool = False
    ) -> str:
        """Where the browser signs in.

        With ``ask_credentials`` the provider asks for them even if it still has a session.
        """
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

    def remove_expired_sessions(
        self, now: datetime, unused_since: datetime, app_unused_since: datetime | None = None
    ) -> None:
        """Delete sessions past their maximum age or unused since the limit of their kind.

        Without ``app_unused_since`` no session of the app counts as unused.
        """
        ...


class LoginHandoverStore(Protocol):
    def add_handover(self, handover: LoginHandover) -> None: ...

    def take_handover(self, code_key: str) -> LoginHandover | None:
        """Return and delete the handover in one step, so its code works only once."""
        ...

    def remove_expired_handovers(self, now: datetime) -> None: ...


__all__ = [
    "AuthenticationStoreError",
    "IdentityProvider",
    "IdentityProviderUnavailableError",
    "LoginAttemptStore",
    "LoginHandoverStore",
    "LoginRejectedError",
    "SessionStore",
]
