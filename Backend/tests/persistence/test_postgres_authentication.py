from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

pytest.importorskip("psycopg")

from story_game.application import RunInitiator  # noqa: E402
from story_game.application.authentication import (  # noqa: E402
    AuthenticationStoreError,
    LoginAttempt,
    LoginSession,
    ProvenLogin,
    VerifiedCaller,
)
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresAuthenticationStore,
    PostgresConnectionFactory,
)
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

# Long ago, so removing expired rows cannot touch real ones.
NOW = datetime(2001, 1, 1, 12, tzinfo=UTC)
PREFIX = "test-login-"


@pytest.fixture
def store(postgres_store) -> Iterator[PostgresAuthenticationStore]:  # noqa: F811
    _, connections = postgres_store
    yield PostgresAuthenticationStore(connections)
    with connections.connect() as connection:
        connection.execute("DELETE FROM login_attempts WHERE state LIKE %s", (f"{PREFIX}%",))
        connection.execute("DELETE FROM login_sessions WHERE session_key LIKE %s", (f"{PREFIX}%",))


def _name() -> str:
    return f"{PREFIX}{uuid4().hex}"


def _session(last_used_at: datetime = NOW, expires_at: datetime | None = None) -> LoginSession:
    caller = VerifiedCaller(
        RunInitiator("http://provider.test", "user-1"), frozenset({"admin", "other"}), None
    )
    return LoginSession(
        _name(), ProvenLogin(caller, "hint"), last_used_at, expires_at or NOW + timedelta(days=7)
    )


def test_an_attempt_can_be_taken_once(store: PostgresAuthenticationStore) -> None:
    attempt = LoginAttempt(_name(), "nonce", "verifier", "/library", NOW + timedelta(minutes=10))
    store.add_attempt(attempt)

    assert store.take_attempt(attempt.state) == attempt
    assert store.take_attempt(attempt.state) is None


def test_expired_attempts_are_removed(store: PostgresAuthenticationStore) -> None:
    expired = LoginAttempt(_name(), "n", "v", "/", NOW)
    valid = LoginAttempt(_name(), "n", "v", "/", NOW + timedelta(seconds=1))
    store.add_attempt(expired)
    store.add_attempt(valid)

    store.remove_expired_attempts(NOW)

    assert store.take_attempt(expired.state) is None
    assert store.take_attempt(valid.state) == valid


def test_a_session_is_kept_marked_and_removed(store: PostgresAuthenticationStore) -> None:
    session = _session()
    store.add_session(session)
    assert store.load_session(session.key) == session

    later = NOW + timedelta(hours=1)
    store.mark_session_used(session.key, later)
    loaded = store.load_session(session.key)
    assert loaded is not None and loaded.last_used_at == later

    removed = store.remove_session(session.key)
    assert removed is not None and removed.login == session.login
    assert store.remove_session(session.key) is None
    store.mark_session_used(session.key, later)
    assert store.load_session(session.key) is None


def test_expired_and_unused_sessions_are_removed(store: PostgresAuthenticationStore) -> None:
    expired = _session(expires_at=NOW)
    unused = _session(last_used_at=NOW - timedelta(hours=12))
    valid = _session()
    for session in (expired, unused, valid):
        store.add_session(session)

    store.remove_expired_sessions(NOW, NOW - timedelta(hours=12))

    assert store.load_session(expired.key) is None
    assert store.load_session(unused.key) is None
    assert store.load_session(valid.key) == valid


def test_an_unreachable_database_is_an_application_failure() -> None:
    store = PostgresAuthenticationStore(
        PostgresConnectionFactory("postgresql://nobody@localhost:1/none?connect_timeout=1")
    )

    with pytest.raises(AuthenticationStoreError):
        store.load_session("key")
