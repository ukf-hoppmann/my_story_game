"""The admin endpoints for the prompt sets (role ``admin`` only)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.auth import KeycloakTokenVerifier, VerifiedCaller
from story_game.api.config import ApiSettings
from story_game.api.dependencies import require_admin
from story_game.application import RunInitiator
from story_game.application.prompt_management import SeedPromptPackages, SeedPromptPackagesRequest
from story_game.application.prompt_sets import (
    ListPromptSets,
    PromptSetOperations,
    PromptSetSeedSource,
    SelectPromptSet,
)
from story_game.domain import StableId
from story_game.infrastructure.llm import FilePromptPackageCatalog, FilePromptSetCatalog
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import (
    ISSUER,
    _FakeJwksClient,
    _token,
    _token_with_roles,
)
from tests.application.prompt_store_double import InMemoryPromptStore
from tests.application.test_prompt_sets import _ActiveLabel

URL = "/api/v1/admin/prompt-sets"
ROOT = Path(__file__).parents[2] / "prompts"
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)


def _operations() -> PromptSetOperations:
    files, sets = FilePromptPackageCatalog(ROOT), FilePromptSetCatalog(ROOT)
    store, active = InMemoryPromptStore(), _ActiveLabel()
    clock = lambda: datetime.now(UTC)  # noqa: E731
    SeedPromptPackages(files, store, store, StableId.new, clock).apply(SeedPromptPackagesRequest())
    SeedPromptPackages(PromptSetSeedSource(sets), store, store, StableId.new, clock).apply(
        SeedPromptPackagesRequest()
    )
    return PromptSetOperations(
        list=ListPromptSets(sets, store, active), select=SelectPromptSet(sets, store, active)
    )


def _app(operations: PromptSetOperations | None):  # type: ignore[no-untyped-def]
    dependencies = replace(build_dependencies(MemoryGameStore()), prompt_sets=operations)
    return create_app(
        dependencies, settings=ApiSettings(keycloak_issuer=ISSUER, keycloak_audience=None)
    )


@pytest.fixture
def admin() -> Iterator[TestClient]:
    app = _app(_operations())
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        yield client


@pytest.fixture
def secured() -> Iterator[TestClient]:
    with TestClient(_app(_operations())) as client:
        client.app.state.token_verifier = KeycloakTokenVerifier(ISSUER, None)
        client.app.state.token_verifier._jwks_client = _FakeJwksClient()  # type: ignore[attr-defined]
        yield client


def test_listing_starts_with_the_default_active(admin: TestClient) -> None:
    response = admin.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["active"] == "default"
    assert body["sets"][0] == {"label": "default", "is_active": True, "missing_options": []}
    assert {"gemini", "chatgpt"} <= {item["label"] for item in body["sets"]}


def test_selecting_a_set_makes_it_the_active_one(admin: TestClient) -> None:
    response = admin.put(URL, json={"label": "gemini"})

    assert response.status_code == 200
    assert response.json()["active"] == "gemini"
    assert admin.get(URL).json()["active"] == "gemini"


def test_an_unknown_set_is_not_found(admin: TestClient) -> None:
    response = admin.put(URL, json={"label": "nope"})

    assert response.status_code == 404
    assert response.json()["error"] == "not_found"
    assert admin.get(URL).json()["active"] == "default"


@pytest.mark.parametrize(
    ("method", "body"), [("GET", None), ("PUT", {"label": "gemini"})]
)
def test_only_an_admin_may_use_the_routes(
    secured: TestClient, method: str, body: dict[str, Any] | None
) -> None:
    def call(token: str | None) -> int:
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        return secured.request(method, URL, json=body, headers=headers).status_code

    assert call(None) == 401
    assert call(_token()) == 403
    assert call(_token_with_roles(["offline_access"])) == 403
    assert call(_token_with_roles(["admin"])) == 200
