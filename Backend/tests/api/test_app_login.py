"""The Android app's login over HTTP: way back into the app, code exchange, bearer header."""

from __future__ import annotations

import base64
import hashlib
import logging
from collections.abc import Iterator
from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.access_log import HideLoginAnswer
from story_game.api.config import ApiSettings
from story_game.application import RunInitiator
from story_game.application.authentication import LoginRejectedError, VerifiedCaller
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from tests.api.sessions import ORIGIN
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import (
    CALLBACK,
    FRONTEND,
    LOGIN,
    LOGOUT,
    NOBODY,
    SESSION,
    _admin_probe,
    _client,
)
from tests.application.authentication_double import (
    ISSUER,
    FakeIdentityProvider,
    InMemoryAuthenticationStore,
    build_authentication,
)
from tests.infrastructure.log_capture import CapturedLogs

APP_SESSION = "/api/v1/auth/app/session"
APP = "io.github.ukf-hoppmann.storygame://login"
APP_ORIGIN = "https://localhost"
VERIFIER = "v" * 43
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode()[:43]
REPORT = "/api/v1/diagnostics/frontend-errors"
BODY = {"source": "a", "message": "b"}


@pytest.fixture
def provider() -> FakeIdentityProvider:
    return FakeIdentityProvider(
        VerifiedCaller(RunInitiator(ISSUER, "user-1"), frozenset({"admin"}), "lena")
    )


@pytest.fixture
def store() -> InMemoryAuthenticationStore:
    return InMemoryAuthenticationStore()


@pytest.fixture
def client(store, provider) -> Iterator[TestClient]:
    with _client(store, provider) as test_client:
        yield test_client


def _start(client: TestClient) -> str:
    started = client.get(LOGIN, params={"app_challenge": CHALLENGE})
    assert started.status_code == 302
    return parse_qs(urlsplit(started.headers["location"]).query)["state"][0]


def _finish(client: TestClient):  # type: ignore[no-untyped-def]
    return client.get(CALLBACK, params={"code": "code", "state": _start(client)})


def _code(client: TestClient) -> str:
    location = _finish(client).headers["location"]
    return parse_qs(urlsplit(location).query)["code"][0]


def _bearer(client: TestClient) -> dict[str, str]:
    answer = client.post(APP_SESSION, json={"code": _code(client), "verifier": VERIFIER})
    assert answer.status_code == 200
    return {"Authorization": f"Bearer {answer.json()['session_token']}"}


def test_the_app_is_led_back_into_itself_without_a_cookie(client, store) -> None:
    finished = _finish(client)

    assert finished.status_code == 303
    location = finished.headers["location"]
    assert location.startswith(f"{APP}?code=")
    assert finished.headers["cache-control"] == "no-store"
    assert "story_game_session" not in client.cookies
    assert "story_game_login" not in client.cookies
    assert "story_game_login_app" not in client.cookies
    assert store.sessions == {}


def test_the_app_cookie_looks_like_the_login_cookie(client) -> None:
    cookies = client.get(LOGIN, params={"app_challenge": CHALLENGE}).headers.get_list("set-cookie")
    login = next(c for c in cookies if c.startswith("story_game_login="))
    app = next(c for c in cookies if c.startswith("story_game_login_app="))

    assert app.split(";")[1:] == login.split(";")[1:]


def test_the_whole_way_of_the_app(client, store) -> None:
    code = _code(client)
    answer = client.post(APP_SESSION, json={"code": code, "verifier": VERIFIER})

    assert answer.status_code == 200
    assert answer.headers["cache-control"] == "no-store"
    assert list(answer.json()) == ["session_token"]
    assert "set-cookie" not in answer.headers
    header = {"Authorization": f"Bearer {answer.json()['session_token']}"}
    assert client.get(SESSION, headers=header).json() == {
        "authenticated": True,
        "username": "lena",
        "is_admin": False,
    }
    assert client.get("/api/v1/runs", headers=header).status_code == 200


@pytest.mark.parametrize("challenge", ["", "a" * 42, "a" * 44, "a" * 42 + "=", "a" * 42 + "+"])
def test_a_malformed_challenge_is_refused(client, store, challenge) -> None:
    assert client.get(LOGIN, params={"app_challenge": challenge}).status_code == 422
    assert store.attempts == {}


def test_every_refused_exchange_answers_the_same(client) -> None:
    wrong = client.post(APP_SESSION, json={"code": _code(client), "verifier": "w" * 43})
    unknown = client.post(APP_SESSION, json={"code": "unknown", "verifier": VERIFIER})
    code = _code(client)
    client.post(APP_SESSION, json={"code": code, "verifier": VERIFIER})
    twice = client.post(APP_SESSION, json={"code": code, "verifier": VERIFIER})

    for answer in (wrong, unknown, twice):
        assert answer.status_code == 401
        assert answer.json() == unknown.json()
        assert answer.json()["error"] == "unauthorized"


@pytest.mark.parametrize("body", [{}, {"code": "c"}, {"code": "", "verifier": "v"}])
def test_an_incomplete_exchange_is_refused(client, body) -> None:
    assert client.post(APP_SESSION, json=body).status_code == 422


def test_a_failed_app_login_leads_back_into_the_app(client, provider, store) -> None:
    provider.fail_with = LoginRejectedError("nein")

    finished = _finish(client)

    assert finished.headers["location"] == f"{APP}?error=1"
    assert "story_game_login_app" not in client.cookies
    assert store.sessions == {} and store.handovers == {}


def test_an_app_login_without_a_valid_attempt_still_leads_into_the_app(client, store) -> None:
    _start(client)
    store.attempts.clear()

    finished = client.get(CALLBACK, params={"code": "code", "state": "unknown"})

    assert finished.headers["location"] == f"{APP}?error=1"


def test_a_login_that_cannot_start_leads_back_into_the_app(client, store) -> None:
    store.broken = True

    started = client.get(LOGIN, params={"app_challenge": CHALLENGE})

    assert started.headers["location"] == f"{APP}?error=1"


def test_a_website_login_after_an_aborted_app_login_stays_on_the_website(client, provider) -> None:
    _start(client)
    started = client.get(LOGIN)
    assert "story_game_login_app" not in client.cookies
    provider.fail_with = LoginRejectedError("nein")
    state = parse_qs(urlsplit(started.headers["location"]).query)["state"][0]

    finished = client.get(CALLBACK, params={"code": "code", "state": state})

    assert finished.headers["location"] == f"{FRONTEND}/?login_error=1"


def _browser_session_id(client: TestClient) -> str:
    state = parse_qs(urlsplit(client.get(LOGIN).headers["location"]).query)["state"][0]
    client.get(CALLBACK, params={"code": "code", "state": state})
    return client.cookies["story_game_session"]


def test_a_cookie_session_in_the_header_is_refused(client, store) -> None:
    header = {"Authorization": f"Bearer {_browser_session_id(client)}", "Origin": ORIGIN}
    client.cookies.clear()

    assert client.get("/api/v1/runs", headers=header).status_code == 401
    assert client.get(SESSION, headers=header).json() == NOBODY
    assert client.post(LOGOUT, headers=header).status_code == 200
    assert len(store.sessions) == 1


def test_an_app_session_in_the_cookie_is_refused(client, store) -> None:
    token = _bearer(client)["Authorization"].removeprefix("Bearer ")
    client.cookies.set("story_game_session", token)

    assert client.get("/api/v1/runs").status_code == 401
    assert client.get(SESSION).json() == NOBODY
    assert client.post(LOGOUT, headers={"Origin": ORIGIN}).status_code == 200
    assert len(store.sessions) == 1


@pytest.mark.parametrize("value", ["", "Bearer", "Bearer unknown", "Basic abc"])
def test_with_a_header_the_cookie_never_counts(client, value) -> None:
    _browser_session_id(client)
    header = {"Authorization": value}

    assert client.get("/api/v1/runs", headers=header).status_code == 401
    assert client.get(SESSION, headers=header).json() == NOBODY


def test_writing_with_the_header_needs_no_origin(client) -> None:
    header = _bearer(client)

    assert client.post(REPORT, json=BODY, headers=header).status_code == 204


def test_the_app_has_no_admin_rights(client) -> None:
    _admin_probe(client)

    answer = client.get("/__admin_probe", headers=_bearer(client))

    assert answer.status_code == 403 and answer.json()["error"] == "forbidden"


def test_the_app_can_sign_out_without_touching_the_browser(client, store) -> None:
    _browser_session_id(client)
    header = _bearer(client)

    answer = client.post(LOGOUT, headers=header)

    assert answer.status_code == 200
    assert "set-cookie" not in answer.headers
    assert client.get("/api/v1/runs", headers=header).status_code == 401
    assert client.get("/api/v1/runs").status_code == 200


def test_the_app_origin_may_read_but_not_write_with_a_cookie(client) -> None:
    preflight = client.options(
        "/api/v1/runs",
        headers={
            "Origin": APP_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert preflight.headers["access-control-allow-origin"] == APP_ORIGIN
    assert APP_ORIGIN not in ApiSettings().cors_allowed_origins
    _browser_session_id(client)

    assert client.post(REPORT, json=BODY, headers={"Origin": APP_ORIGIN}).status_code == 403


def test_no_log_shows_code_secret_or_token(store, provider, caplog, capsys) -> None:
    logs = CapturedLogs()
    dependencies = replace(
        build_dependencies(MemoryGameStore()),
        authentication=build_authentication(
            store, provider, diagnostics=RouterDiagnosticsLog(logs.router)
        ),
    )
    settings = ApiSettings(frontend_url=FRONTEND)
    caplog.set_level(logging.DEBUG)
    with TestClient(
        create_app(dependencies, settings=settings),
        base_url=settings.public_url,
        follow_redirects=False,
    ) as client:
        code = _code(client)
        token = client.post(APP_SESSION, json={"code": code, "verifier": VERIFIER}).json()[
            "session_token"
        ]
        client.post(APP_SESSION, json={"code": code, "verifier": VERIFIER})
        client.get("/api/v1/runs", headers={"Authorization": f"Bearer {token}"})

    assert [entry["event"] for entry in logs.entries].count("login_failed") == 1
    # The test client's own request log shows addresses the server never logs.
    server = "\n".join(r.getMessage() for r in caplog.records if r.name != "httpx")
    written = capsys.readouterr()
    everything = server + written.out + written.err + repr(logs.entries)
    for secret in (code, VERIFIER, token):
        assert secret not in everything


def test_the_access_log_does_not_show_the_login_answer_of_the_app() -> None:
    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "POST", APP_SESSION, "1.1", 200), None,
    )

    assert HideLoginAnswer().filter(record)
    assert record.getMessage() == f'1.2.3.4:5 - "POST {APP_SESSION} HTTP/1.1" 200'
