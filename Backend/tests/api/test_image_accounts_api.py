"""The admin endpoints for the account that renders new scene images."""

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
from story_game.application.image_accounts import (
    GetImageAccounts,
    ImageAccountDirectoryError,
    ImageAccountOperations,
    ImageAccountStoreError,
    SelectImageAccount,
)
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import ISSUER, _FakeJwksClient, _token
from tests.application.image_account_double import (
    PRIVATE,
    STUDIO,
    InMemoryImageAccountDirectory,
    InMemoryImageAccountSelectionStore,
)

URL = "/api/v1/admin/image/accounts"
ACTIVE_URL = f"{URL}/active"
NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)
ACCOUNTS = [
    {"account_id": "privat", "label": "Privat"},
    {"account_id": "studio", "label": "Studio"},
]


def _app(operations: ImageAccountOperations | None):  # type: ignore[no-untyped-def]
    dependencies = replace(build_dependencies(MemoryGameStore()), image_accounts=operations)
    return create_app(
        dependencies, settings=ApiSettings(keycloak_issuer=ISSUER, keycloak_audience=None)
    )


@pytest.fixture
def directory() -> InMemoryImageAccountDirectory:
    return InMemoryImageAccountDirectory(PRIVATE, STUDIO)


@pytest.fixture
def store() -> InMemoryImageAccountSelectionStore:
    return InMemoryImageAccountSelectionStore()


@pytest.fixture
def operations(
    directory: InMemoryImageAccountDirectory, store: InMemoryImageAccountSelectionStore
) -> ImageAccountOperations:
    return ImageAccountOperations(
        get=GetImageAccounts(directory, store),
        select=SelectImageAccount(directory, store, now=lambda: NOW),
    )


@pytest.fixture
def admin(operations: ImageAccountOperations) -> Iterator[TestClient]:
    app = _app(operations)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        yield client


def test_the_first_account_is_active_until_an_admin_selects_one(admin: TestClient) -> None:
    response = admin.get(URL)

    assert response.status_code == 200
    assert response.json() == {
        "accounts": ACCOUNTS,
        "active_account_id": "privat",
        "updated_at": None,
        "updated_by": None,
    }


def test_an_admin_selects_another_account(admin: TestClient) -> None:
    saved = admin.put(ACTIVE_URL, json={"account_id": "studio"})

    assert saved.status_code == 200
    assert saved.json() == admin.get(URL).json()
    assert saved.json()["active_account_id"] == "studio"
    assert saved.json()["updated_by"] == "testadmin"


def test_an_unknown_account_is_refused_with_its_own_code(
    admin: TestClient, store: InMemoryImageAccountSelectionStore
) -> None:
    response = admin.put(ACTIVE_URL, json={"account_id": "unbekannt"})

    assert response.status_code == 422
    assert response.json()["error"] == "image_account_unknown"
    assert store.stored is None


def test_unreadable_accounts_are_reported_with_the_reason(
    admin: TestClient, directory: InMemoryImageAccountDirectory
) -> None:
    directory.fail_with = ImageAccountDirectoryError("accounts.privat.url fehlt")

    response = admin.get(URL)

    assert response.status_code == 500
    assert response.json()["error"] == "image_accounts_unreadable"
    assert "accounts.privat.url fehlt" in response.json()["detail"]


def test_a_store_failure_is_reported_as_unavailable(
    admin: TestClient, store: InMemoryImageAccountSelectionStore
) -> None:
    store.fail_with = ImageAccountStoreError("kaputt")

    assert admin.get(URL).status_code == 503
    assert admin.get(URL).json()["error"] == "persistence_unavailable"


def test_without_the_scene_image_feature_there_are_no_accounts() -> None:
    app = _app(None)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        responses = [client.get(URL), client.put(ACTIVE_URL, json={"account_id": "privat"})]

    assert [r.status_code for r in responses] == [409, 409]
    assert {r.json()["error"] for r in responses} == {"scene_image_disabled"}


def test_a_player_without_the_admin_role_neither_sees_nor_selects_accounts(
    operations: ImageAccountOperations, store: InMemoryImageAccountSelectionStore
) -> None:
    with TestClient(_app(operations)) as client:
        client.app.state.token_verifier = KeycloakTokenVerifier(ISSUER, None)
        client.app.state.token_verifier._jwks_client = _FakeJwksClient()  # type: ignore[attr-defined]
        client.headers["Authorization"] = f"Bearer {_token()}"

        assert client.get(URL).status_code == 403
        assert client.put(ACTIVE_URL, json={"account_id": "studio"}).status_code == 403
    assert store.stored is None
