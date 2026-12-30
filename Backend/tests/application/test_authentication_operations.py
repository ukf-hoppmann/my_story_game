"""Login attempts and sessions: what is accepted, for how long, and what ends it."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from story_game.application import Failure, Success
from story_game.application.authentication import (
    AuthenticationErrorKind,
    AuthenticationOperations,
    CompleteLoginRequest,
    EndSessionRequest,
    IdentityProviderUnavailableError,
    LoginRejectedError,
    ResolveSessionRequest,
    StartLoginRequest,
)
from tests.application.authentication_double import (
    FakeIdentityProvider,
    InMemoryAuthenticationStore,
    build_authentication,
)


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
    return FakeIdentityProvider()


@pytest.fixture
def authentication(
    store: InMemoryAuthenticationStore, provider: FakeIdentityProvider, clock: Clock
) -> AuthenticationOperations:
    return build_authentication(store, provider, clock)


def _start(authentication: AuthenticationOperations, return_to: str = "/library") -> str:
    started = authentication.start_login.apply(StartLoginRequest(return_to))
    assert isinstance(started, Success)
    return started.data.state


def _sign_in(authentication: AuthenticationOperations) -> str:
    state = _start(authentication)
    completed = authentication.complete_login.apply(CompleteLoginRequest("code", state, state))
    assert isinstance(completed, Success)
    return completed.data.session_id


def _kind(result: object) -> AuthenticationErrorKind:
    assert isinstance(result, Failure)
    return result.error.kind


def test_a_login_leads_back_and_signs_the_user_in(authentication, provider, store) -> None:
    state = _start(authentication, "/stories/1?x=2")
    attempt = store.attempts[state]

    completed = authentication.complete_login.apply(CompleteLoginRequest("code", state, state))

    assert isinstance(completed, Success)
    assert completed.data.return_to == "/stories/1?x=2"
    assert provider.redeemed == [("code", attempt.nonce, attempt.code_verifier)]
    resolved = authentication.resolve_session.apply(ResolveSessionRequest(completed.data.session_id))
    assert resolved == Success(provider.caller)


def test_the_store_never_sees_the_session_id(authentication, store) -> None:
    session_id = _sign_in(authentication)

    assert session_id not in store.sessions
    assert session_id not in repr(store.sessions)


@pytest.mark.parametrize(
    "target", ["", "library", "//evil.test", "https://evil.test", "/\\evil.test", "/a\nb"]
)
def test_a_return_address_outside_the_frontend_becomes_the_start_page(
    authentication, store, target: str
) -> None:
    state = _start(authentication, target)

    assert store.attempts[state].return_to == "/"


def test_an_attempt_works_only_once(authentication) -> None:
    state = _start(authentication)
    request = CompleteLoginRequest("code", state, state)
    authentication.complete_login.apply(request)

    assert _kind(authentication.complete_login.apply(request)) == "login_rejected"


@pytest.mark.parametrize("browser_state", [None, "", "another", "ä"])
def test_an_answer_for_another_browser_is_rejected(
    authentication, provider, store, browser_state: str | None
) -> None:
    state = _start(authentication)

    result = authentication.complete_login.apply(CompleteLoginRequest("code", state, browser_state))

    assert _kind(result) == "login_rejected"
    assert provider.redeemed == [] and store.sessions == {}
    assert state in store.attempts, "a foreign browser must not use up the attempt"


def test_an_expired_attempt_is_rejected(authentication, clock, provider) -> None:
    state = _start(authentication)
    clock.now += timedelta(minutes=10)

    result = authentication.complete_login.apply(CompleteLoginRequest("code", state, state))

    assert _kind(result) == "login_rejected"
    assert provider.redeemed == []


def test_an_answer_without_a_code_is_rejected(authentication) -> None:
    state = _start(authentication)

    result = authentication.complete_login.apply(CompleteLoginRequest(None, state, state))

    assert _kind(result) == "login_rejected"


@pytest.mark.parametrize(
    ("raised", "kind"),
    [
        (LoginRejectedError("nein"), "login_rejected"),
        (IdentityProviderUnavailableError("weg"), "provider_unavailable"),
    ],
)
def test_a_failure_of_the_provider_creates_no_session(
    authentication, provider, store, raised: Exception, kind: str
) -> None:
    provider.fail_with = raised
    state = _start(authentication)

    result = authentication.complete_login.apply(CompleteLoginRequest("code", state, state))

    assert _kind(result) == kind
    assert store.sessions == {}


@pytest.mark.parametrize("session_id", [None, "", "unknown"])
def test_without_a_known_session_nobody_is_signed_in(authentication, session_id) -> None:
    result = authentication.resolve_session.apply(ResolveSessionRequest(session_id))

    assert _kind(result) == "not_signed_in"


def test_a_session_ends_after_the_idle_time(authentication, clock, store) -> None:
    session_id = _sign_in(authentication)
    clock.now += timedelta(hours=11)
    assert isinstance(authentication.resolve_session.apply(ResolveSessionRequest(session_id)), Success)
    clock.now += timedelta(hours=11)
    assert isinstance(authentication.resolve_session.apply(ResolveSessionRequest(session_id)), Success)
    clock.now += timedelta(hours=12)

    assert _kind(authentication.resolve_session.apply(ResolveSessionRequest(session_id))) == (
        "not_signed_in"
    )
    assert store.sessions == {}


def test_a_session_in_constant_use_ends_after_the_maximum(authentication, clock) -> None:
    session_id = _sign_in(authentication)
    for _ in range(27):
        clock.now += timedelta(hours=6)
        assert isinstance(
            authentication.resolve_session.apply(ResolveSessionRequest(session_id)), Success
        )
    clock.now += timedelta(hours=6)

    assert _kind(authentication.resolve_session.apply(ResolveSessionRequest(session_id))) == (
        "not_signed_in"
    )


def test_many_requests_at_once_record_the_use_only_once(authentication, clock, store) -> None:
    session_id = _sign_in(authentication)
    clock.now += timedelta(minutes=5)
    for _ in range(5):
        authentication.resolve_session.apply(ResolveSessionRequest(session_id))

    assert store.writes_of_use == 1


def test_after_the_logout_the_session_is_gone(authentication, store) -> None:
    session_id = _sign_in(authentication)

    ended = authentication.end_session.apply(EndSessionRequest(session_id))

    assert isinstance(ended, Success)
    assert ended.data.logout_url == "http://provider.test/logout?hint=logout-hint"
    assert store.sessions == {}
    assert _kind(authentication.resolve_session.apply(ResolveSessionRequest(session_id))) == (
        "not_signed_in"
    )


@pytest.mark.parametrize("session_id", [None, "unknown"])
def test_a_logout_without_a_session_succeeds(authentication, session_id) -> None:
    ended = authentication.end_session.apply(EndSessionRequest(session_id))

    assert isinstance(ended, Success) and ended.data.logout_url is None


def test_a_new_login_removes_expired_rows(authentication, clock, store) -> None:
    _sign_in(authentication)
    _start(authentication)
    clock.now += timedelta(days=8)

    _sign_in(authentication)

    assert len(store.sessions) == 1 and store.attempts == {}


def test_a_broken_store_is_a_typed_failure_everywhere(authentication, store) -> None:
    store.broken = True

    for result in (
        authentication.start_login.apply(StartLoginRequest("/")),
        authentication.complete_login.apply(CompleteLoginRequest("c", "s", "s")),
        authentication.resolve_session.apply(ResolveSessionRequest("id")),
        authentication.end_session.apply(EndSessionRequest("id")),
    ):
        assert _kind(result) == "store_unavailable"
