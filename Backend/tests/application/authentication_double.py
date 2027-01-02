"""In-memory stores and a fake provider for login and session."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import count

from story_game.application import RunInitiator
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.authentication import (
    AuthenticationOperations,
    AuthenticationStoreError,
    CompleteLogin,
    EndSession,
    LoginAttempt,
    LoginHandover,
    LoginSession,
    ProvenLogin,
    RedeemLoginHandover,
    ResolveSession,
    SessionKind,
    SessionLifetime,
    StartLogin,
    VerifiedCaller,
)

ISSUER = "http://provider.test/realm"
LIFETIME = SessionLifetime(idle=timedelta(hours=12), maximum=timedelta(days=7))


class InMemoryAuthenticationStore:
    def __init__(self) -> None:
        self.attempts: dict[str, LoginAttempt] = {}
        self.sessions: dict[str, LoginSession] = {}
        self.handovers: dict[str, LoginHandover] = {}
        self.writes_of_use = 0
        self.broken = False

    def _check(self) -> None:
        if self.broken:
            raise AuthenticationStoreError("Speicher kaputt")

    def add_attempt(self, attempt: LoginAttempt) -> None:
        self._check()
        self.attempts[attempt.state] = attempt

    def take_attempt(self, state: str) -> LoginAttempt | None:
        self._check()
        return self.attempts.pop(state, None)

    def remove_expired_attempts(self, now: datetime) -> None:
        self._check()
        self.attempts = {k: v for k, v in self.attempts.items() if v.expires_at > now}

    def add_session(self, session: LoginSession) -> None:
        self._check()
        self.sessions[session.key] = session

    def load_session(self, key: str) -> LoginSession | None:
        self._check()
        return self.sessions.get(key)

    def mark_session_used(self, key: str, used_at: datetime) -> None:
        self._check()
        self.writes_of_use += 1
        if key in self.sessions:
            self.sessions[key] = replace(self.sessions[key], last_used_at=used_at)

    def remove_session(self, key: str) -> LoginSession | None:
        self._check()
        return self.sessions.pop(key, None)

    def remove_expired_sessions(
        self, now: datetime, unused_since: datetime, app_unused_since: datetime | None = None
    ) -> None:
        self._check()
        since = {SessionKind.BROWSER: unused_since, SessionKind.APP: app_unused_since}
        self.sessions = {
            k: v
            for k, v in self.sessions.items()
            if (v.expires_at is None or v.expires_at > now)
            and ((limit := since[v.kind]) is None or v.last_used_at > limit)
        }

    def add_handover(self, handover: LoginHandover) -> None:
        self._check()
        self.handovers[handover.code_key] = handover

    def take_handover(self, code_key: str) -> LoginHandover | None:
        self._check()
        return self.handovers.pop(code_key, None)

    def remove_expired_handovers(self, now: datetime) -> None:
        self._check()
        self.handovers = {k: v for k, v in self.handovers.items() if v.expires_at > now}


class FakeIdentityProvider:
    """Accepts any code; ``fail_with`` makes the exchange fail."""

    def __init__(self, caller: VerifiedCaller | None = None) -> None:
        self.caller = caller or VerifiedCaller(RunInitiator(ISSUER, "user-1"), frozenset(), "lena")
        self.redeemed: list[tuple[str, str, str]] = []
        self.fail_with: Exception | None = None
        self.asked_for_credentials: list[bool] = []

    def login_url(
        self, *, state: str, nonce: str, code_verifier: str, ask_credentials: bool = False
    ) -> str:
        self.asked_for_credentials.append(ask_credentials)
        return f"http://provider.test/login?state={state}"

    def redeem(self, *, code: str, nonce: str, code_verifier: str) -> ProvenLogin:
        if self.fail_with is not None:
            raise self.fail_with
        self.redeemed.append((code, nonce, code_verifier))
        return ProvenLogin(self.caller, "logout-hint")

    def logout_url(self, logout_hint: str) -> str:
        return f"http://provider.test/logout?hint={logout_hint}"


def numbered_secrets() -> Callable[[], str]:
    numbers = count(1)
    return lambda: f"secret-{next(numbers)}"


def build_authentication(
    store: InMemoryAuthenticationStore | None = None,
    provider: FakeIdentityProvider | None = None,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    lifetime: SessionLifetime = LIFETIME,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> AuthenticationOperations:
    store = store or InMemoryAuthenticationStore()
    provider = provider or FakeIdentityProvider()
    new_secret = numbered_secrets()
    return AuthenticationOperations(
        start_login=StartLogin(provider, store, new_secret, now, diagnostics),
        complete_login=CompleteLogin(
            provider, store, store, store, lifetime, new_secret, now, diagnostics
        ),
        redeem_handover=RedeemLoginHandover(
            store, store, lifetime, new_secret, now, diagnostics
        ),
        resolve_session=ResolveSession(store, lifetime, now),
        end_session=EndSession(provider, store),
    )
