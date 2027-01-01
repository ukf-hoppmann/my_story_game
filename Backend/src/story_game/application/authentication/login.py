"""Start a login at the identity provider and turn its answer into a session."""

from __future__ import annotations

import hmac
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    LoginFailed,
    NullDiagnosticsLog,
)

from .errors import AuthenticationError, AuthenticationErrorKind
from .models import LoginAttempt, LoginHandover, LoginSession, ProvenLogin, SessionLifetime
from .ports import (
    AuthenticationStoreError,
    IdentityProvider,
    IdentityProviderUnavailableError,
    LoginAttemptStore,
    LoginHandoverStore,
    LoginRejectedError,
    SessionStore,
)
from .session_key import session_key

ATTEMPT_LIFETIME = timedelta(minutes=10)
HANDOVER_LIFETIME = timedelta(minutes=2)


@dataclass(frozen=True, slots=True)
class StartLoginRequest:
    return_to: str
    """Path in the frontend to show after the login."""
    app_challenge: str | None = field(default=None, repr=False)
    """Set when the app signs in: the hash of the secret only the app knows."""


@dataclass(frozen=True, slots=True)
class LoginStarted:
    login_url: str = field(repr=False)
    state: str = field(repr=False)
    """Must be kept by the browser that started the login."""


class StartLogin:
    def __init__(
        self,
        provider: IdentityProvider,
        attempts: LoginAttemptStore,
        new_secret: Callable[[], str],
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._diagnostics = diagnostics
        self._provider = provider
        self._attempts = attempts
        self._new_secret = new_secret
        self._now = now

    def apply(
        self, request: StartLoginRequest
    ) -> OperationResult[LoginStarted, AuthenticationError]:
        now = self._now()
        attempt = LoginAttempt(
            state=self._new_secret(),
            nonce=self._new_secret(),
            code_verifier=self._new_secret(),
            return_to=_path_in_frontend(request.return_to),
            expires_at=now + ATTEMPT_LIFETIME,
            app_challenge=request.app_challenge,
        )
        try:
            self._attempts.remove_expired_attempts(now)
            self._attempts.add_attempt(attempt)
        except AuthenticationStoreError as error:
            return Failure(_recorded(_store_unavailable(error), self._diagnostics))
        url = self._provider.login_url(
            state=attempt.state,
            nonce=attempt.nonce,
            code_verifier=attempt.code_verifier,
            # The app must not be signed in silently by a provider session of the browser.
            ask_credentials=attempt.app_challenge is not None,
        )
        return Success(LoginStarted(url, attempt.state))


@dataclass(frozen=True, slots=True)
class CompleteLoginRequest:
    code: str | None = field(repr=False)
    """``None`` when the provider answered without one, e.g. after a cancelled login."""
    state: str | None = field(repr=False)
    browser_state: str | None = field(repr=False)
    """The state kept by the browser; it must match the one in the answer."""


@dataclass(frozen=True, slots=True)
class LoginCompleted:
    session_id: str = field(repr=False)
    return_to: str


@dataclass(frozen=True, slots=True)
class AppLoginCompleted:
    """The app gets no session yet, only a code it can exchange once."""

    code: str = field(repr=False)


class CompleteLogin:
    def __init__(
        self,
        provider: IdentityProvider,
        attempts: LoginAttemptStore,
        sessions: SessionStore,
        handovers: LoginHandoverStore,
        lifetime: SessionLifetime,
        new_secret: Callable[[], str],
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._diagnostics = diagnostics
        self._provider = provider
        self._attempts = attempts
        self._sessions = sessions
        self._handovers = handovers
        self._lifetime = lifetime
        self._new_secret = new_secret
        self._now = now

    def apply(
        self, request: CompleteLoginRequest
    ) -> OperationResult[LoginCompleted | AppLoginCompleted, AuthenticationError]:
        result = self._complete(request)
        if isinstance(result, Failure):
            _recorded(result.error, self._diagnostics)
        return result

    def _complete(
        self, request: CompleteLoginRequest
    ) -> OperationResult[LoginCompleted | AppLoginCompleted, AuthenticationError]:
        if not request.state or not request.browser_state:
            return Failure(_rejected("Die Anmeldung wurde nicht in diesem Browser begonnen"))
        if not hmac.compare_digest(request.state.encode(), request.browser_state.encode()):
            return Failure(_rejected("Die Anmeldung wurde nicht in diesem Browser begonnen"))
        try:
            attempt = self._attempts.take_attempt(request.state)
            if attempt is None or attempt.expires_at <= self._now():
                return Failure(_rejected("Die Anmeldung ist abgelaufen oder schon verwendet"))
            if not request.code:
                return Failure(_rejected("Der Anbieter hat die Anmeldung nicht bestätigt"))
            login = self._provider.redeem(
                code=request.code, nonce=attempt.nonce, code_verifier=attempt.code_verifier
            )
            if attempt.app_challenge is not None:
                return Success(self._hand_over(login, attempt.app_challenge))
            session_id = self._new_secret()
            now = self._now()
            remove_expired_sessions(self._sessions, self._lifetime, now)
            self._sessions.add_session(
                LoginSession(session_key(session_id), login, now, now + self._lifetime.maximum)
            )
        except LoginRejectedError as error:
            return Failure(_rejected(str(error)))
        except IdentityProviderUnavailableError as error:
            return Failure(
                AuthenticationError(AuthenticationErrorKind.PROVIDER_UNAVAILABLE, str(error))
            )
        except AuthenticationStoreError as error:
            return Failure(_store_unavailable(error))
        return Success(LoginCompleted(session_id, attempt.return_to))

    def _hand_over(self, login: ProvenLogin, app_challenge: str) -> AppLoginCompleted:
        code = self._new_secret()
        now = self._now()
        self._handovers.remove_expired_handovers(now)
        self._handovers.add_handover(
            LoginHandover(
                session_key(code),
                app_challenge,
                login.caller.initiator,
                login.caller.username,
                login.logout_hint,
                now + HANDOVER_LIFETIME,
            )
        )
        return AppLoginCompleted(code)


def remove_expired_sessions(
    sessions: SessionStore, lifetime: SessionLifetime, now: datetime
) -> None:
    """Each kind of session has its own idle limit; used wherever a session is created."""
    sessions.remove_expired_sessions(now, now - lifetime.idle, now - lifetime.app_idle)


def _path_in_frontend(value: str) -> str:
    """Only a path stays; anything a browser could read as another address becomes ``/``."""
    if (
        not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or not value.isprintable()
    ):
        return "/"
    return value


def _recorded(error: AuthenticationError, diagnostics: DiagnosticsLog) -> AuthenticationError:
    diagnostics.record(LoginFailed(error.kind.value, error.message))
    return error


def _rejected(message: str) -> AuthenticationError:
    return AuthenticationError(AuthenticationErrorKind.LOGIN_REJECTED, message)


def _store_unavailable(error: AuthenticationStoreError) -> AuthenticationError:
    return AuthenticationError(AuthenticationErrorKind.STORE_UNAVAILABLE, str(error))


__all__ = [
    "AppLoginCompleted",
    "CompleteLogin",
    "CompleteLoginRequest",
    "LoginCompleted",
    "LoginStarted",
    "StartLogin",
    "StartLoginRequest",
]
