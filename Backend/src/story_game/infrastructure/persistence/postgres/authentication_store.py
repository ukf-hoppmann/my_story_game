"""PostgreSQL adapter for started logins, handovers to the app, and sessions."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

import psycopg

from story_game.application.authentication import (
    AuthenticationStoreError,
    LoginAttempt,
    LoginAttemptStore,
    LoginHandover,
    LoginHandoverStore,
    LoginSession,
    ProvenLogin,
    SessionKind,
    SessionStore,
    VerifiedCaller,
)
from story_game.application.run_initiator import RunInitiator

from .connection import PostgresConnectionFactory


class PostgresAuthenticationStore(LoginAttemptStore, LoginHandoverStore, SessionStore):
    """Every method is one statement and therefore atomic on its own."""

    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def add_attempt(self, attempt: LoginAttempt) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO login_attempts (
                    state, nonce, code_verifier, return_to, expires_at, app_challenge
                ) VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    attempt.state,
                    attempt.nonce,
                    attempt.code_verifier,
                    attempt.return_to,
                    attempt.expires_at,
                    attempt.app_challenge,
                ),
            )

    def take_attempt(self, state: str) -> LoginAttempt | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                DELETE FROM login_attempts WHERE state = %s
                RETURNING state, nonce, code_verifier, return_to, expires_at, app_challenge
                """,
                (state,),
            ).fetchone()
        return None if row is None else LoginAttempt(**row)

    def remove_expired_attempts(self, now: datetime) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM login_attempts WHERE expires_at <= %s", (now,))

    def add_session(self, session: LoginSession) -> None:
        caller = session.login.caller
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO login_sessions (
                    session_key, issuer, subject, username, roles, logout_hint,
                    last_used_at, expires_at, kind
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    session.key,
                    caller.initiator.issuer,
                    caller.initiator.subject,
                    caller.username,
                    sorted(caller.roles),
                    session.login.logout_hint,
                    session.last_used_at,
                    session.expires_at,
                    session.kind.value,
                ),
            )

    def load_session(self, key: str) -> LoginSession | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM login_sessions WHERE session_key = %s", (key,)
            ).fetchone()
        return None if row is None else _session(row)

    def mark_session_used(self, key: str, used_at: datetime) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE login_sessions SET last_used_at = %s WHERE session_key = %s",
                (used_at, key),
            )

    def remove_session(self, key: str) -> LoginSession | None:
        with self._connection() as connection:
            row = connection.execute(
                "DELETE FROM login_sessions WHERE session_key = %s RETURNING *", (key,)
            ).fetchone()
        return None if row is None else _session(row)

    def remove_expired_sessions(
        self, now: datetime, unused_since: datetime, app_unused_since: datetime | None = None
    ) -> None:
        # A comparison with NULL is never true: app sessions then stay.
        with self._connection() as connection:
            connection.execute(
                """
                DELETE FROM login_sessions
                WHERE expires_at <= %s
                    OR (kind = 'browser' AND last_used_at <= %s)
                    OR (kind = 'app' AND last_used_at <= %s)
                """,
                (now, unused_since, app_unused_since),
            )

    def add_handover(self, handover: LoginHandover) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO login_handovers (
                    code_key, app_challenge, issuer, subject, username, logout_hint, expires_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    handover.code_key,
                    handover.app_challenge,
                    handover.initiator.issuer,
                    handover.initiator.subject,
                    handover.username,
                    handover.logout_hint,
                    handover.expires_at,
                ),
            )

    def take_handover(self, code_key: str) -> LoginHandover | None:
        with self._connection() as connection:
            row = connection.execute(
                "DELETE FROM login_handovers WHERE code_key = %s RETURNING *", (code_key,)
            ).fetchone()
        if row is None:
            return None
        return LoginHandover(
            row["code_key"],
            row["app_challenge"],
            RunInitiator(row["issuer"], row["subject"]),
            row["username"],
            row["logout_hint"],
            row["expires_at"],
        )

    def remove_expired_handovers(self, now: datetime) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM login_handovers WHERE expires_at <= %s", (now,))

    @contextmanager
    def _connection(self) -> Iterator[psycopg.Connection[Any]]:
        try:
            with self._connections.connect() as connection:
                yield connection
        except psycopg.Error as error:
            raise AuthenticationStoreError(
                "Die Anmeldungen konnten nicht gelesen oder gespeichert werden"
            ) from error


def _session(row: dict[str, Any]) -> LoginSession:
    caller = VerifiedCaller(
        RunInitiator(row["issuer"], row["subject"]), frozenset(row["roles"]), row["username"]
    )
    return LoginSession(
        row["session_key"],
        ProvenLogin(caller, row["logout_hint"]),
        row["last_used_at"],
        row["expires_at"],
        SessionKind(row["kind"]),
    )


__all__ = ["PostgresAuthenticationStore"]
