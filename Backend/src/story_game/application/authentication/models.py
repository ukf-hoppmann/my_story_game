"""Values of a login through an identity provider."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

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


@dataclass(frozen=True, slots=True)
class LoginSession:
    """A signed-in browser. ``key`` is derived from the session id, never the id itself."""

    key: str = field(repr=False)
    login: ProvenLogin
    last_used_at: datetime
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class SessionLifetime:
    """A session ends after ``idle`` without use, at the latest after ``maximum``."""

    idle: timedelta
    maximum: timedelta

    def __post_init__(self) -> None:
        if self.idle <= timedelta(0) or self.maximum <= timedelta(0):
            raise ValueError("Die Dauer einer Sitzung muss größer als null sein")


__all__ = [
    "LoginAttempt",
    "LoginSession",
    "ProvenLogin",
    "SessionLifetime",
    "VerifiedCaller",
]
