"""Find out who a session belongs to, and end it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import AuthenticationError, AuthenticationErrorKind
from .models import SessionKind, SessionLifetime, VerifiedCaller
from .ports import AuthenticationStoreError, IdentityProvider, SessionStore
from .session_key import session_key

USE_RECORDED_EVERY = timedelta(minutes=1)
"""A page sends many requests at once; not each of them needs a write."""


@dataclass(frozen=True, slots=True)
class ResolveSessionRequest:
    session_id: str | None = field(repr=False)
    kind: SessionKind = SessionKind.BROWSER
    """How the id arrived; a session of the other kind does not count."""


class ResolveSession:
    def __init__(
        self, sessions: SessionStore, lifetime: SessionLifetime, now: Callable[[], datetime]
    ) -> None:
        self._sessions = sessions
        self._lifetime = lifetime
        self._now = now

    def apply(
        self, request: ResolveSessionRequest
    ) -> OperationResult[VerifiedCaller, AuthenticationError]:
        if not request.session_id:
            return Failure(_not_signed_in())
        key = session_key(request.session_id)
        now = self._now()
        try:
            session = self._sessions.load_session(key)
            if session is None or session.kind is not request.kind:
                return Failure(_not_signed_in())
            idle = self._lifetime.idle_for(session.kind)
            too_old = session.expires_at is not None and session.expires_at <= now
            if too_old or session.last_used_at + idle <= now:
                self._sessions.remove_session(key)
                return Failure(_not_signed_in())
            if now - session.last_used_at >= min(USE_RECORDED_EVERY, idle / 2):
                self._sessions.mark_session_used(key, now)
        except AuthenticationStoreError as error:
            return Failure(_store_unavailable(error))
        return Success(session.login.caller)


@dataclass(frozen=True, slots=True)
class EndSessionRequest:
    session_id: str | None = field(repr=False)
    kind: SessionKind = SessionKind.BROWSER


@dataclass(frozen=True, slots=True)
class SessionEnded:
    logout_url: str | None = field(repr=False)
    """Where the browser also signs out at the provider; ``None`` without a session."""


class EndSession:
    def __init__(self, provider: IdentityProvider, sessions: SessionStore) -> None:
        self._provider = provider
        self._sessions = sessions

    def apply(
        self, request: EndSessionRequest
    ) -> OperationResult[SessionEnded, AuthenticationError]:
        if not request.session_id:
            return Success(SessionEnded(None))
        try:
            key = session_key(request.session_id)
            session = self._sessions.load_session(key)
            # The kind of a session never changes, so looking first is safe.
            if session is not None and session.kind is request.kind:
                session = self._sessions.remove_session(key)
            else:
                session = None
        except AuthenticationStoreError as error:
            return Failure(_store_unavailable(error))
        if session is None:
            return Success(SessionEnded(None))
        return Success(SessionEnded(self._provider.logout_url(session.login.logout_hint)))


def _not_signed_in() -> AuthenticationError:
    return AuthenticationError(AuthenticationErrorKind.NOT_SIGNED_IN, "Du bist nicht angemeldet")


def _store_unavailable(error: AuthenticationStoreError) -> AuthenticationError:
    return AuthenticationError(AuthenticationErrorKind.STORE_UNAVAILABLE, str(error))


__all__ = [
    "EndSession",
    "EndSessionRequest",
    "ResolveSession",
    "ResolveSessionRequest",
    "SessionEnded",
]
