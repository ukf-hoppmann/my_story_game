"""Login, session, and logout over HTTP, with the app wired as ``create_app`` does it.

Only the identity provider and the store are doubles; no dependency is overridden.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace
from typing import Annotated
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.access_log import HideLoginAnswer
from story_game.api.config import ApiSettings
from story_game.api.dependencies import require_admin
from story_game.application import RunInitiator
from story_game.application.authentication import LoginRejectedError, VerifiedCaller
from tests.api.sessions import ORIGIN, sign_in
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.application.authentication_double import (
    ISSUER,
    FakeIdentityProvider,
    InMemoryAuthenticationStore,
    build_authentication,
)

FRONTEND = "http://game.test"
LOGIN = "/api/v1/auth/login"
CALLBACK = "/api/v1/auth/callback"
LOGOUT = "/api/v1/auth/logout"
SESSION = "/api/v1/session"
NOBODY = {"authenticated": False, "username": None, "is_admin": False}


@pytest.fixture
def provider() -> FakeIdentityProvider:
    return FakeIdentityProvider()


@pytest.fixture
def store() -> InMemoryAuthenticationStore:
    return InMemoryAuthenticationStore()


def _client(
    store: InMemoryAuthenticationStore,
    provider: FakeIdentityProvider,
    settings: ApiSettings = ApiSettings(frontend_url=FRONTEND),
) -> TestClient:
    dependencies = replace(
        build_dependencies(MemoryGameStore()),
        authentication=build_authentication(store, provider),
    )
    base_url = settings.public_url
    return TestClient(
        create_app(dependencies, settings=settings), base_url=base_url, follow_redirects=False
    )


@pytest.fixture
def client(
    store: InMemoryAuthenticationStore, provider: FakeIdentityProvider
) -> Iterator[TestClient]:
    with _client(store, provider) as test_client:
        yield test_client


def _login(client: TestClient, return_to: str = "/library"):  # type: ignore[no-untyped-def]
    started = client.get(LOGIN, params={"return_to": return_to})
    assert started.status_code == 302
    state = parse_qs(urlsplit(started.headers["location"]).query)["state"][0]
    return client.get(CALLBACK, params={"code": "code", "state": state})


def test_a_login_leads_to_the_provider_and_back_to_the_page(client: TestClient) -> None:
    assert client.get(SESSION).json() == NOBODY

    finished = _login(client, "/stories/1")

    assert finished.status_code == 303
    assert finished.headers["location"] == f"{FRONTEND}/stories/1?signed_in=1"
    assert client.get(SESSION).json() == {
        "authenticated": True,
        "username": "lena",
        "is_admin": False,
    }
    assert client.get("/api/v1/runs").status_code == 200


def test_the_session_cookie_is_hidden_from_scripts_and_other_sites(client: TestClient) -> None:
    cookie = next(
        value
        for value in _login(client).headers.get_list("set-cookie")
        if value.startswith("story_game_session=")
    )

    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/" in cookie
    assert "Domain" not in cookie and "Secure" not in cookie


def test_behind_https_all_cookies_are_secure(
    store: InMemoryAuthenticationStore, provider: FakeIdentityProvider
) -> None:
    settings = ApiSettings(public_url="https://api.game.test", frontend_url="https://game.test")
    with _client(store, provider, settings) as client:
        started = client.get(LOGIN)
        assert "Secure" in started.headers["set-cookie"]
        assert "Secure" in _login(client).headers["set-cookie"]


def test_a_failed_login_leads_to_the_start_page_without_details(
    client: TestClient, provider: FakeIdentityProvider
) -> None:
    provider.fail_with = LoginRejectedError("falscher Issuer")

    finished = _login(client)

    assert finished.headers["location"] == f"{FRONTEND}/?login_error=1"
    assert client.get(SESSION).json() == NOBODY


def test_an_answer_for_another_browser_creates_no_session(
    client: TestClient, store: InMemoryAuthenticationStore
) -> None:
    client.get(LOGIN)
    state = next(iter(store.attempts))
    client.cookies.clear()

    finished = client.get(CALLBACK, params={"code": "code", "state": state})

    assert finished.headers["location"] == f"{FRONTEND}/?login_error=1"
    assert store.sessions == {}


def test_the_mark_of_a_login_keeps_the_query_of_the_page(client: TestClient) -> None:
    location = _login(client, "/settings?tab=images").headers["location"]

    assert location == f"{FRONTEND}/settings?tab=images&signed_in=1"


@pytest.mark.parametrize("target", ["//evil.test", "https://evil.test/", "/\\evil.test"])
def test_the_login_never_leads_to_another_site(client: TestClient, target: str) -> None:
    assert _login(client, target).headers["location"] == f"{FRONTEND}/?signed_in=1"


def test_after_the_logout_no_other_tab_gets_through(
    client: TestClient, store: InMemoryAuthenticationStore
) -> None:
    _login(client)
    other_tab = dict(client.cookies)
    origin = {"Origin": ORIGIN}

    answer = client.post(LOGOUT, headers=origin)

    assert answer.json() == {"logout_url": "http://provider.test/logout?hint=logout-hint"}
    assert "story_game_session" not in client.cookies
    client.cookies.update(other_tab)
    assert client.get("/api/v1/runs").status_code == 401
    assert client.get(SESSION).json() == NOBODY
    assert client.post(LOGOUT, headers=origin).json() == {"logout_url": f"{FRONTEND}/"}


@pytest.mark.parametrize("origin", [None, "null", "http://evil.test", f"{ORIGIN}.evil.test"])
def test_a_writing_request_from_elsewhere_is_refused(
    client: TestClient, store: InMemoryAuthenticationStore, origin: str | None
) -> None:
    _login(client)
    headers = {} if origin is None else {"Origin": origin}

    report = client.post(
        "/api/v1/diagnostics/frontend-errors",
        json={"source": "a", "message": "b"},
        headers=headers,
    )

    assert report.status_code == 403 and report.json()["error"] == "forbidden"
    assert client.post(LOGOUT, headers=headers).status_code == 403
    assert len(store.sessions) == 1


def test_a_writing_request_of_the_frontend_is_accepted(client: TestClient) -> None:
    _login(client)

    response = client.post(
        "/api/v1/diagnostics/frontend-errors",
        json={"source": "a", "message": "b"},
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 204


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Bearer abc"}, {"Cookie": "story_game_session=abc"}]
)
def test_a_request_without_a_valid_session_is_rejected(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/runs", headers=headers)

    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"


def test_an_unreadable_session_store_is_not_the_same_as_signed_out(
    client: TestClient, store: InMemoryAuthenticationStore
) -> None:
    _login(client)
    store.broken = True

    for path in (SESSION, "/api/v1/runs"):
        response = client.get(path)
        assert response.status_code == 503
        assert response.json()["error"] == "persistence_unavailable"
    assert client.get(LOGIN).headers["location"] == f"{FRONTEND}/?login_error=1"


def _admin_probe(client: TestClient) -> None:
    @client.app.get("/__admin_probe")  # type: ignore[attr-defined]
    def probe(caller: Annotated[VerifiedCaller, Depends(require_admin)]) -> dict[str, str]:
        return {"subject": caller.initiator.subject, "username": caller.username or ""}


def test_an_admin_endpoint_needs_a_session_with_the_admin_role(client: TestClient) -> None:
    _admin_probe(client)

    assert client.get("/__admin_probe").status_code == 401
    other = client.get("/__admin_probe", headers=sign_in(client, "offline_access"))
    assert other.status_code == 403 and other.json()["error"] == "forbidden"
    admin = client.get(
        "/__admin_probe", headers=sign_in(client, "admin", username="testadmin", subject="a-1")
    )
    assert admin.json() == {"subject": "a-1", "username": "testadmin"}


def test_the_session_tells_the_frontend_about_the_admin_role(
    store: InMemoryAuthenticationStore,
) -> None:
    admin = VerifiedCaller(RunInitiator(ISSUER, "a-1"), frozenset({"admin"}), None)
    with _client(store, FakeIdentityProvider(admin)) as client:
        _login(client)

        assert client.get(SESSION).json() == {
            "authenticated": True,
            "username": None,
            "is_admin": True,
        }


def test_the_access_log_does_not_show_the_login_answer() -> None:
    def logged(path: str) -> str:
        record = logging.LogRecord(
            "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
            ("1.2.3.4:5", "GET", path, "1.1", 303), None,
        )
        assert HideLoginAnswer().filter(record)
        return record.getMessage()

    assert logged(f"{CALLBACK}?code=geheim&state=x") == f'1.2.3.4:5 - "GET {CALLBACK} HTTP/1.1" 303'
    assert "revision=3" in logged("/api/v1/runs/1?revision=3")
