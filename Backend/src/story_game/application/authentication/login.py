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
from .models import LoginAttempt, LoginSession, SessionLifetime
from .ports import (
    AuthenticationStoreError,
    IdentityProvider,
    IdentityProviderUnavailableError,
    LoginAttemptStore,
    LoginRejectedError,
    SessionStore,
)
from .session_key import session_key

ATTEMPT_LIFETIME = timedelta(minutes=10)


@dataclass(frozen=True, slots=True)
class StartLoginRequest:
    return_to: str
    """Path in the frontend to show after the login."""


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
        )
        try:
            self._attempts.remove_expired_attempts(now)
            self._attempts.add_attempt(attempt)
        except AuthenticationStoreError as error:
            return Failure(_recorded(_store_unavailable(error), self._diagnostics))
        url = self._provider.login_url(
            state=attempt.state, nonce=attempt.nonce, code_verifier=attempt.code_verifier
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


class CompleteLogin:
    def __init__(
        self,
        provider: IdentityProvider,
        attempts: LoginAttemptStore,
        sessions: SessionStore,
        lifetime: SessionLifetime,
        new_secret: Callable[[], str],
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._diagnostics = diagnostics
        self._provider = provider
        self._attempts = attempts
        self._sessions = sessions
        self._lifetime = lifetime
        self._new_secret = new_secret
        self._now = now

    def apply(
        self, request: CompleteLoginRequest
    ) -> OperationResult[LoginCompleted, AuthenticationError]:
        result = self._complete(request)
        if isinstance(result, Failure):
            _recorded(result.error, self._diagnostics)
        return result

    def _complete(
        self, request: CompleteLoginRequest
    ) -> OperationResult[LoginCompleted, AuthenticationError]:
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
            session_id = self._new_secret()
            now = self._now()
            self._sessions.remove_expired_sessions(now, now - self._lifetime.idle)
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
    "CompleteLogin",
    "CompleteLoginRequest",
    "LoginCompleted",
    "LoginStarted",
    "StartLogin",
    "StartLoginRequest",
]
