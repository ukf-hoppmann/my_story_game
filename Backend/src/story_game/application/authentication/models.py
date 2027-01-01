"""Values of a login through an identity provider."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum

from story_game.application.run_initiator import RunInitiator


@dataclass(frozen=True, slots=True)
class VerifiedCaller:
    """A verified identity together with its roles in this application."""

    initiator: RunInitiator
    roles: frozenset[str]
    username: str | None = None
    """Name for display; ``None`` when the provider sent none."""


@dataclass(frozen=True, slots=True)
class ProvenLogin:
    """What the identity provider confirmed about a login."""

    caller: VerifiedCaller
    logout_hint: str = field(repr=False)
    """Tells the provider at logout which of its sessions to end."""


@dataclass(frozen=True, slots=True)
class LoginAttempt:
    """A login that was started and waits for the provider's answer."""

    state: str = field(repr=False)
    nonce: str = field(repr=False)
    code_verifier: str = field(repr=False)
    return_to: str
    expires_at: datetime
    app_challenge: str | None = field(default=None, repr=False)
    """Set for a login of the app: the hash of the secret only the app knows."""


@dataclass(frozen=True, slots=True)
class LoginHandover:
    """A finished login of the app that waits for the app to fetch its session.

    ``code_key`` is derived from the one-time code, never the code itself.
    No roles are handed over: the app has none.
    """

    code_key: str = field(repr=False)
    app_challenge: str = field(repr=False)
    initiator: RunInitiator
    username: str | None
    logout_hint: str = field(repr=False)
    expires_at: datetime


class SessionKind(StrEnum):
    BROWSER = "browser"
    APP = "app"


@dataclass(frozen=True, slots=True)
class LoginSession:
    """A signed-in browser or app. ``key`` is derived from the session id, never the id itself."""

    key: str = field(repr=False)
    login: ProvenLogin
    last_used_at: datetime
    expires_at: datetime | None
    """``None``: no maximum age, only the idle time ends the session (the app)."""
    kind: SessionKind = SessionKind.BROWSER


@dataclass(frozen=True, slots=True)
class SessionLifetime:
    """A browser session ends after ``idle`` without use, at the latest after ``maximum``.

    A session of the app ends after ``app_idle`` without use.
    """

    idle: timedelta
    maximum: timedelta
    app_idle: timedelta = timedelta(days=90)

    def idle_for(self, kind: SessionKind) -> timedelta:
        return self.app_idle if kind is SessionKind.APP else self.idle

    def __post_init__(self) -> None:
        if min(self.idle, self.maximum, self.app_idle) <= timedelta(0):
            raise ValueError("Die Dauer einer Sitzung muss größer als null sein")


__all__ = [
    "LoginAttempt",
    "LoginHandover",
    "LoginSession",
    "ProvenLogin",
    "SessionKind",
    "SessionLifetime",
    "VerifiedCaller",
]
