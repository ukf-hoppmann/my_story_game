"""Login of the Android app: handover, its one-time redemption, and the app's session."""

from __future__ import annotations

import base64
import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from story_game.application import Failure, RunInitiator, Success
from story_game.application.authentication import (
    AppLoginCompleted,
    AuthenticationErrorKind,
    AuthenticationOperations,
    CompleteLoginRequest,
    EndSessionRequest,
    RedeemLoginHandoverRequest,
    ResolveSessionRequest,
    SessionKind,
    StartLoginRequest,
    VerifiedCaller,
)
from story_game.application.authentication.session_key import session_key
from tests.application.authentication_double import (
    ISSUER,
    FakeIdentityProvider,
    InMemoryAuthenticationStore,
    build_authentication,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog

VERIFIER = "v" * 43
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode()[:43]


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 30, 12, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def store() -> InMemoryAuthenticationStore:
    return InMemoryAuthenticationStore()


@pytest.fixture
def provider() -> FakeIdentityProvider:
    return FakeIdentityProvider(
        VerifiedCaller(RunInitiator(ISSUER, "user-1"), frozenset({"admin"}), "lena")
    )


@pytest.fixture
def diagnostics() -> FakeDiagnosticsLog:
    return FakeDiagnosticsLog()


@pytest.fixture
def authentication(store, provider, clock, diagnostics) -> AuthenticationOperations:
    return build_authentication(store, provider, clock, diagnostics=diagnostics)


def _app_code(authentication: AuthenticationOperations) -> str:
    started = authentication.start_login.apply(StartLoginRequest("/", CHALLENGE))
    assert isinstance(started, Success)
    state = started.data.state
    completed = authentication.complete_login.apply(CompleteLoginRequest("code", state, state))
    assert isinstance(completed, Success) and isinstance(completed.data, AppLoginCompleted)
    return completed.data.code


def _redeem(authentication, code: str, verifier: str = VERIFIER):  # type: ignore[no-untyped-def]
    return authentication.redeem_handover.apply(RedeemLoginHandoverRequest(code, verifier))


def _app_token(authentication: AuthenticationOperations) -> str:
    redeemed = _redeem(authentication, _app_code(authentication))
    assert isinstance(redeemed, Success)
    return redeemed.data.session_token


def _resolve(authentication, token: str, kind: SessionKind = SessionKind.APP):  # type: ignore[no-untyped-def]
    return authentication.resolve_session.apply(ResolveSessionRequest(token, kind))


def _kind(result: object) -> AuthenticationErrorKind:
    assert isinstance(result, Failure)
    return result.error.kind


def test_an_app_login_asks_for_the_credentials_and_a_website_login_does_not(
    authentication, provider
) -> None:
    authentication.start_login.apply(StartLoginRequest("/"))
    authentication.start_login.apply(StartLoginRequest("/", CHALLENGE))

    assert provider.asked_for_credentials == [False, True]


def test_an_app_login_creates_a_handover_and_no_session(authentication, store, clock) -> None:
    code = _app_code(authentication)

    assert store.sessions == {}
    (handover,) = store.handovers.values()
    assert handover.code_key == session_key(code)
    assert handover.app_challenge == CHALLENGE
    assert handover.initiator == RunInitiator(ISSUER, "user-1")
    assert handover.username == "lena"
    assert handover.logout_hint == "logout-hint"
    assert handover.expires_at == clock.now + timedelta(minutes=2)
    assert code not in repr(store.handovers)


def test_the_code_buys_a_session_without_roles_and_without_maximum_age(
    authentication, store, clock
) -> None:
    token = _app_token(authentication)

    (session,) = store.sessions.values()
    assert session.key == session_key(token) and session.kind is SessionKind.APP
    assert session.expires_at is None
    assert _resolve(authentication, token) == Success(
        VerifiedCaller(RunInitiator(ISSUER, "user-1"), frozenset(), "lena")
    )
    assert store.handovers == {}


def test_a_code_works_only_once(authentication) -> None:
    code = _app_code(authentication)
    assert isinstance(_redeem(authentication, code), Success)

    assert _kind(_redeem(authentication, code)) == "login_rejected"


def test_a_wrong_secret_uses_up_the_code(authentication, store) -> None:
    code = _app_code(authentication)

    assert _kind(_redeem(authentication, code, "w" * 43)) == "login_rejected"
    assert _kind(_redeem(authentication, code)) == "login_rejected"
    assert store.sessions == {}


@pytest.mark.parametrize(("seconds", "works"), [(119, True), (120, False)])
def test_a_code_is_valid_for_two_minutes(authentication, clock, seconds, works) -> None:
    code = _app_code(authentication)
    clock.now += timedelta(seconds=seconds)

    assert isinstance(_redeem(authentication, code), Success) is works


def test_every_refusal_reads_the_same_and_the_reason_is_only_logged(
    authentication, clock, diagnostics
) -> None:
    wrong = _app_code(authentication)
    late = _app_code(authentication)
    results = [_redeem(authentication, "unknown"), _redeem(authentication, wrong, "w" * 43)]
    clock.now += timedelta(minutes=3)
    results.append(_redeem(authentication, late))

    assert len({result.error for result in results}) == 1
    reasons = [event.message for event in diagnostics.recorded]
    assert len(set(reasons)) == 3
    for secret in (wrong, late, VERIFIER, "w" * 43):
        assert secret not in repr(diagnostics.recorded) + repr(results)


def test_a_new_handover_removes_expired_ones(authentication, clock, store) -> None:
    _app_code(authentication)
    clock.now += timedelta(minutes=3)

    _app_code(authentication)

    assert len(store.handovers) == 1


@pytest.mark.parametrize(("days", "works"), [(89, True), (90, False)])
def test_an_app_session_ends_after_ninety_days_without_use(
    authentication, clock, store, days, works
) -> None:
    token = _app_token(authentication)
    clock.now += timedelta(days=days)

    assert isinstance(_resolve(authentication, token), Success) is works
    assert bool(store.sessions) is works


def test_an_app_session_in_use_has_no_maximum_age(authentication, clock) -> None:
    token = _app_token(authentication)
    for _ in range(10):
        clock.now += timedelta(days=80)
        assert isinstance(_resolve(authentication, token), Success)


def test_a_session_only_answers_to_its_own_kind(authentication, store) -> None:
    token = _app_token(authentication)
    state = authentication.start_login.apply(StartLoginRequest("/")).data.state
    browser = authentication.complete_login.apply(
        CompleteLoginRequest("code", state, state)
    ).data.session_id

    assert _kind(_resolve(authentication, token, SessionKind.BROWSER)) == "not_signed_in"
    assert _kind(_resolve(authentication, browser, SessionKind.APP)) == "not_signed_in"
    for wrong in (
        EndSessionRequest(token, SessionKind.BROWSER),
        EndSessionRequest(browser, SessionKind.APP),
    ):
        assert authentication.end_session.apply(wrong).data.logout_url is None
    assert len(store.sessions) == 2


def test_the_app_can_sign_out(authentication, store) -> None:
    token = _app_token(authentication)

    ended = authentication.end_session.apply(EndSessionRequest(token, SessionKind.APP))

    assert ended.data.logout_url is not None
    assert store.sessions == {}


def test_a_website_login_keeps_app_sessions_that_rest_longer_than_twelve_hours(
    authentication, clock
) -> None:
    token = _app_token(authentication)
    clock.now += timedelta(days=30)
    state = authentication.start_login.apply(StartLoginRequest("/")).data.state

    authentication.complete_login.apply(CompleteLoginRequest("code", state, state))

    assert isinstance(_resolve(authentication, token), Success)


def test_a_broken_store_is_a_typed_failure(authentication, store) -> None:
    store.broken = True

    assert _kind(_redeem(authentication, "code")) == "store_unavailable"
