"""Signed-in requests for API tests, without an identity provider."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from story_game.api.config import ApiSettings
from story_game.api.dependencies import SESSION_COOKIE
from story_game.application import RunInitiator
from story_game.application.authentication import LoginSession, ProvenLogin, VerifiedCaller
from story_game.application.authentication.session_key import session_key
from tests.application.authentication_double import (
    ISSUER,
    InMemoryAuthenticationStore,
    build_authentication,
)

ORIGIN = ApiSettings().cors_allowed_origins[0]


def sign_in(
    client: TestClient, *roles: str, username: str | None = None, subject: str = "user-1"
) -> dict[str, str]:
    """The headers a browser of our frontend sends for a user who is signed in.

    The app must be running (``with TestClient(app)``).
    """
    state = client.app.state  # type: ignore[attr-defined]
    if not hasattr(state, "test_login_store"):
        state.test_login_store = InMemoryAuthenticationStore()
        state.api_dependencies = replace(
            state.api_dependencies, authentication=build_authentication(state.test_login_store)
        )
    session_id = uuid4().hex
    now = datetime.now(UTC)
    caller = VerifiedCaller(RunInitiator(ISSUER, subject), frozenset(roles), username)
    state.test_login_store.add_session(
        LoginSession(
            session_key(session_id), ProvenLogin(caller, "hint"), now, now + timedelta(days=1)
        )
    )
    return {"Cookie": f"{SESSION_COOKIE}={session_id}", "Origin": ORIGIN}
