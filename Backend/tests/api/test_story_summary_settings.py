"""The admin endpoint for the summary interval."""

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
from story_game.application.story_summary import (
    GetStorySummarySetting,
    SetStorySummarySetting,
    StorySummaryOperations,
    StorySummarySetting,
    StorySummaryStoreError,
)
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import ISSUER, _FakeJwksClient, _token
from tests.application.story_summary_double import InMemoryStorySummarySettingStore

URL = "/api/v1/admin/settings/story-summary"
NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)


def _app(store: InMemoryStorySummarySettingStore):  # type: ignore[no-untyped-def]
    operations = StorySummaryOperations(
        get=GetStorySummarySetting(store, 3),
        set=SetStorySummarySetting(store, now=lambda: NOW),
    )
    dependencies = replace(build_dependencies(MemoryGameStore()), story_summary=operations)
    return create_app(
        dependencies, settings=ApiSettings(keycloak_issuer=ISSUER, keycloak_audience=None)
    )


@pytest.fixture
def store() -> InMemoryStorySummarySettingStore:
    return InMemoryStorySummarySettingStore()


@pytest.fixture
def admin(store: InMemoryStorySummarySettingStore) -> Iterator[TestClient]:
    app = _app(store)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        yield client


def test_the_default_is_shown_until_an_admin_saves(admin: TestClient) -> None:
    response = admin.get(URL)

    assert response.status_code == 200
    assert response.json() == {"interval": 3, "updated_at": None, "updated_by": None}


def test_a_saved_interval_comes_back_with_the_editor(
    admin: TestClient, store: InMemoryStorySummarySettingStore
) -> None:
    response = admin.put(URL, json={"interval": 20})

    assert response.status_code == 200
    assert response.json()["interval"] == 20
    assert response.json()["updated_by"] == "testadmin"
    assert store.stored == StorySummarySetting(20, NOW, "testadmin")
    assert admin.get(URL).json() == response.json()


@pytest.mark.parametrize("interval", [0, 21])
def test_values_outside_the_range_are_rejected(
    admin: TestClient, store: InMemoryStorySummarySettingStore, interval: int
) -> None:
    response = admin.put(URL, json={"interval": interval})

    assert response.status_code == 422
    assert response.json()["error"] == "story_summary_invalid_interval"
    assert store.stored is None


@pytest.mark.parametrize("payload", [{"interval": 1.5}, {"interval": "x"}, {}])
def test_values_that_are_no_whole_number_are_rejected(
    admin: TestClient, store: InMemoryStorySummarySettingStore, payload: dict[str, object]
) -> None:
    assert admin.put(URL, json=payload).status_code == 422
    assert store.stored is None


def test_an_unreachable_store_answers_503(
    admin: TestClient, store: InMemoryStorySummarySettingStore
) -> None:
    store.fail_with = StorySummaryStoreError("weg")

    response = admin.get(URL)

    assert response.status_code == 503
    assert response.json()["error"] == "persistence_unavailable"


def test_a_player_without_the_admin_role_is_rejected(
    store: InMemoryStorySummarySettingStore,
) -> None:
    with TestClient(_app(store)) as client:
        client.app.state.token_verifier = KeycloakTokenVerifier(ISSUER, None)
        client.app.state.token_verifier._jwks_client = _FakeJwksClient()  # type: ignore[attr-defined]
        headers = {"Authorization": f"Bearer {_token()}"}

        assert client.get(URL, headers=headers).status_code == 403
        assert client.put(URL, json={"interval": 2}, headers=headers).status_code == 403
        assert client.get(URL).status_code == 401
    assert store.stored is None
