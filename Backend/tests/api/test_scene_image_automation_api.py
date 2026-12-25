"""The endpoints of the scene-image automation setting (admin and player view)."""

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
from story_game.application.scene_image_automation import (
    GetSceneImageAutomation,
    SceneImageAutomationOperations,
    SceneImageAutomationSetting,
    SceneImageAutomationStoreError,
    SetSceneImageAutomation,
)
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import ISSUER, _FakeJwksClient, _token
from tests.application.scene_image_automation_double import InMemorySceneImageAutomationStore

ADMIN_URL = "/api/v1/admin/settings/scene-image-automation"
PLAYER_URL = "/api/v1/settings/scene-image-automation"
NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)


def _app(store: InMemorySceneImageAutomationStore):  # type: ignore[no-untyped-def]
    operations = SceneImageAutomationOperations(
        get=GetSceneImageAutomation(store), set=SetSceneImageAutomation(store, now=lambda: NOW)
    )
    dependencies = replace(
        build_dependencies(MemoryGameStore()), scene_image_automation=operations
    )
    return create_app(
        dependencies, settings=ApiSettings(keycloak_issuer=ISSUER, keycloak_audience=None)
    )


@pytest.fixture
def store() -> InMemorySceneImageAutomationStore:
    return InMemorySceneImageAutomationStore()


@pytest.fixture
def admin(store: InMemorySceneImageAutomationStore) -> Iterator[TestClient]:
    app = _app(store)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        yield client


@pytest.fixture
def player(store: InMemorySceneImageAutomationStore) -> Iterator[TestClient]:
    with TestClient(_app(store)) as client:
        client.app.state.token_verifier = KeycloakTokenVerifier(ISSUER, None)
        client.app.state.token_verifier._jwks_client = _FakeJwksClient()  # type: ignore[attr-defined]
        client.headers["Authorization"] = f"Bearer {_token()}"
        yield client


def test_the_automation_is_off_until_an_admin_changes_it(admin: TestClient) -> None:
    response = admin.get(ADMIN_URL)

    assert response.status_code == 200
    assert response.json() == {
        "enabled": False,
        "every_turns": 5,
        "updated_at": None,
        "updated_by": None,
    }


def test_an_admin_can_switch_the_automation_on(admin: TestClient) -> None:
    saved = admin.put(ADMIN_URL, json={"enabled": True, "every_turns": 3})

    assert saved.status_code == 200
    assert saved.json()["updated_by"] == "testadmin"
    stored = admin.get(ADMIN_URL).json()
    assert (stored["enabled"], stored["every_turns"]) == (True, 3)


def test_an_invalid_turn_count_is_refused_with_its_own_code(admin: TestClient) -> None:
    response = admin.put(ADMIN_URL, json={"enabled": True, "every_turns": 0})

    assert response.status_code == 422
    assert response.json()["error"] == "scene_image_automation_invalid_every_turns"


def test_a_store_failure_is_reported_as_unavailable(
    admin: TestClient, store: InMemorySceneImageAutomationStore
) -> None:
    store.fail_with = SceneImageAutomationStoreError("kaputt")

    response = admin.get(ADMIN_URL)

    assert response.status_code == 503
    assert response.json()["error"] == "persistence_unavailable"


def test_a_player_without_the_admin_role_cannot_use_the_admin_endpoint(
    player: TestClient, store: InMemorySceneImageAutomationStore
) -> None:
    assert player.get(ADMIN_URL).status_code == 403
    assert player.put(ADMIN_URL, json={"enabled": True, "every_turns": 3}).status_code == 403
    assert store.stored is None


def test_any_signed_in_player_reads_the_rule_without_its_editor(
    player: TestClient, store: InMemorySceneImageAutomationStore
) -> None:
    assert player.get(PLAYER_URL).json() == {"enabled": False, "every_turns": 5}
    store.stored = SceneImageAutomationSetting(True, 3, NOW, "testadmin")
    assert player.get(PLAYER_URL).json() == {"enabled": True, "every_turns": 3}

    del player.headers["Authorization"]
    assert player.get(PLAYER_URL).status_code == 401
