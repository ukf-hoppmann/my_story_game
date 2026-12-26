"""The admin endpoints of the turn schedule."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.auth import KeycloakTokenVerifier, VerifiedCaller
from story_game.api.config import ApiSettings
from story_game.api.dependencies import require_admin
from story_game.application import RunInitiator
from story_game.application.turn_schedule import (
    GetTurnSchedule,
    SetTurnSchedule,
    TurnScheduleOperations,
    TurnScheduleStoreError,
)
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import ISSUER, _FakeJwksClient, _token
from tests.application.turn_schedule_double import InMemoryTurnScheduleStore

URL = "/api/v1/admin/settings/turn-schedule"
CHANGE = {"max_parallel_calls": 2, "summary_alongside_extraction": False}
NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)


def _app(store: InMemoryTurnScheduleStore):  # type: ignore[no-untyped-def]
    operations = TurnScheduleOperations(
        get=GetTurnSchedule(store), set=SetTurnSchedule(store, now=lambda: NOW)
    )
    return create_app(
        replace(build_dependencies(MemoryGameStore()), turn_schedule=operations),
        settings=ApiSettings(keycloak_issuer=ISSUER, keycloak_audience=None),
    )


@pytest.fixture
def store() -> InMemoryTurnScheduleStore:
    return InMemoryTurnScheduleStore()


@pytest.fixture
def admin(store: InMemoryTurnScheduleStore) -> Iterator[TestClient]:
    app = _app(store)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        yield client


def test_three_calls_with_the_summary_alongside_until_an_admin_changes_it(
    admin: TestClient,
) -> None:
    response = admin.get(URL)

    assert response.status_code == 200
    assert response.json() == {
        "max_parallel_calls": 3,
        "summary_alongside_extraction": True,
        "updated_at": None,
        "updated_by": None,
    }


def test_an_admin_can_change_the_schedule(admin: TestClient) -> None:
    saved = admin.put(URL, json=CHANGE)

    assert saved.status_code == 200
    assert saved.json()["updated_by"] == "testadmin"
    assert admin.get(URL).json() == saved.json()
    assert {key: saved.json()[key] for key in CHANGE} == CHANGE


@pytest.mark.parametrize("calls", [0, 5])
def test_an_invalid_number_of_calls_is_refused_with_its_own_code(
    admin: TestClient, calls: int
) -> None:
    response = admin.put(URL, json={**CHANGE, "max_parallel_calls": calls})

    assert response.status_code == 422
    assert response.json()["error"] == "turn_schedule_invalid_max_parallel_calls"


def test_a_store_failure_is_reported_as_unavailable(
    admin: TestClient, store: InMemoryTurnScheduleStore
) -> None:
    store.fail_with = TurnScheduleStoreError("kaputt")

    response = admin.get(URL)

    assert response.status_code == 503
    assert response.json()["error"] == "persistence_unavailable"


def test_a_player_without_the_admin_role_cannot_read_or_change_it(
    store: InMemoryTurnScheduleStore,
) -> None:
    with TestClient(_app(store)) as player:
        player.app.state.token_verifier = KeycloakTokenVerifier(ISSUER, None)
        player.app.state.token_verifier._jwks_client = _FakeJwksClient()  # type: ignore[attr-defined]
        player.headers["Authorization"] = f"Bearer {_token()}"

        assert player.get(URL).status_code == 403
        assert player.put(URL, json=CHANGE).status_code == 403
    assert store.stored is None
