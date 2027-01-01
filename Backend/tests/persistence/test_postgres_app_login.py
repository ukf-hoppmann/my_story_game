"""Storage of the app's login: handovers, and sessions with their kind."""

from __future__ import annotations

from datetime import timedelta

import pytest

pytest.importorskip("psycopg")

from story_game.application import RunInitiator  # noqa: E402
from story_game.application.authentication import (  # noqa: E402
    LoginAttempt,
    LoginHandover,
    LoginSession,
    ProvenLogin,
    SessionKind,
    VerifiedCaller,
)
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresAuthenticationStore,
)
from tests.persistence.test_postgres_authentication import (  # noqa: E402,F401
    NOW,
    _name,
    _session,
    postgres_store,
    store,
)


@pytest.fixture(autouse=True)
def _remove_handovers(postgres_store):  # type: ignore[no-untyped-def]  # noqa: F811
    yield
    _, connections = postgres_store
    with connections.connect() as connection:
        connection.execute("DELETE FROM login_handovers WHERE code_key LIKE 'test-login-%'")


def _handover(expires_in: timedelta = timedelta(minutes=2)) -> LoginHandover:
    return LoginHandover(
        _name(),
        "c" * 43,
        RunInitiator("http://provider.test", "user-1"),
        None,
        "hint",
        NOW + expires_in,
    )


def _app_session(unused: timedelta = timedelta(0)) -> LoginSession:
    caller = VerifiedCaller(RunInitiator("http://provider.test", "user-1"), frozenset(), "lena")
    return LoginSession(
        _name(), ProvenLogin(caller, "hint"), NOW - unused, None, SessionKind.APP
    )


def test_a_handover_can_be_taken_once(store: PostgresAuthenticationStore) -> None:
    handover = _handover()
    store.add_handover(handover)

    assert store.take_handover(handover.code_key) == handover
    assert store.take_handover(handover.code_key) is None


def test_expired_handovers_are_removed(store: PostgresAuthenticationStore) -> None:
    expired = _handover(timedelta(0))
    valid = _handover()
    store.add_handover(expired)
    store.add_handover(valid)

    store.remove_expired_handovers(NOW)

    assert store.take_handover(expired.code_key) is None
    assert store.take_handover(valid.code_key) == valid


def test_an_attempt_remembers_the_challenge_of_the_app(
    store: PostgresAuthenticationStore,
) -> None:
    attempt = LoginAttempt(_name(), "n", "v", "/", NOW + timedelta(minutes=10), "c" * 43)
    store.add_attempt(attempt)

    assert store.take_attempt(attempt.state) == attempt


def test_an_app_session_keeps_its_kind_and_has_no_maximum_age(
    store: PostgresAuthenticationStore,
) -> None:
    session = _app_session()
    store.add_session(session)

    assert store.load_session(session.key) == session


def test_each_kind_of_session_has_its_own_idle_limit(store: PostgresAuthenticationStore) -> None:
    browser = _session(last_used_at=NOW - timedelta(days=1))
    resting = _app_session(timedelta(days=89))
    abandoned = _app_session(timedelta(days=90))
    for session in (browser, resting, abandoned):
        store.add_session(session)

    store.remove_expired_sessions(NOW, NOW - timedelta(hours=12), NOW - timedelta(days=90))

    assert store.load_session(browser.key) is None
    assert store.load_session(resting.key) == resting
    assert store.load_session(abandoned.key) is None


def test_without_a_limit_for_the_app_its_sessions_stay(
    store: PostgresAuthenticationStore,
) -> None:
    session = _app_session(timedelta(days=400))
    store.add_session(session)

    store.remove_expired_sessions(NOW, NOW - timedelta(hours=12))

    assert store.load_session(session.key) == session
