"""Exchange the one-time code of an app login for a session of the app."""

from __future__ import annotations

import base64
import hashlib
import hmac
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    LoginFailed,
    NullDiagnosticsLog,
)

from .errors import AuthenticationError, AuthenticationErrorKind
from .login import remove_expired_sessions
from .models import LoginSession, ProvenLogin, SessionKind, SessionLifetime, VerifiedCaller
from .ports import AuthenticationStoreError, LoginHandoverStore, SessionStore
from .session_key import session_key

_REFUSED = "Die Anmeldung konnte nicht abgeschlossen werden"
"""The only answer to a refused code; why it was refused is in the log alone."""


@dataclass(frozen=True, slots=True)
class RedeemLoginHandoverRequest:
    code: str = field(repr=False)
    verifier: str = field(repr=False)
    """The secret whose hash the app sent when it started the login."""


@dataclass(frozen=True, slots=True)
class AppSessionStarted:
    session_token: str = field(repr=False)


class RedeemLoginHandover:
    def __init__(
        self,
        handovers: LoginHandoverStore,
        sessions: SessionStore,
        lifetime: SessionLifetime,
        new_secret: Callable[[], str],
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._handovers = handovers
        self._sessions = sessions
        self._lifetime = lifetime
        self._new_secret = new_secret
        self._now = now
        self._diagnostics = diagnostics

    def apply(
        self, request: RedeemLoginHandoverRequest
    ) -> OperationResult[AppSessionStarted, AuthenticationError]:
        try:
            # Taken before any check: a wrong secret uses up the code as well.
            handover = self._handovers.take_handover(session_key(request.code))
            if handover is None:
                return self._refused("Der Code ist unbekannt oder schon verwendet")
            now = self._now()
            if handover.expires_at <= now:
                return self._refused("Der Code ist abgelaufen")
            if not hmac.compare_digest(
                _challenge(request.verifier).encode(), handover.app_challenge.encode()
            ):
                return self._refused("Das Geheimnis passt nicht zum Code")
            token = self._new_secret()
            caller = VerifiedCaller(handover.initiator, frozenset(), handover.username)
            remove_expired_sessions(self._sessions, self._lifetime, now)
            self._sessions.add_session(
                LoginSession(
                    session_key(token),
                    ProvenLogin(caller, handover.logout_hint),
                    now,
                    None,
                    SessionKind.APP,
                )
            )
        except AuthenticationStoreError as error:
            kind = AuthenticationErrorKind.STORE_UNAVAILABLE
            self._diagnostics.record(LoginFailed(kind.value, str(error)))
            return Failure(AuthenticationError(kind, str(error)))
        return Success(AppSessionStarted(token))

    def _refused(self, reason: str) -> Failure[AuthenticationError]:
        kind = AuthenticationErrorKind.LOGIN_REJECTED
        self._diagnostics.record(LoginFailed(kind.value, reason))
        return Failure(AuthenticationError(kind, _REFUSED))


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


__all__ = ["AppSessionStarted", "RedeemLoginHandover", "RedeemLoginHandoverRequest"]
