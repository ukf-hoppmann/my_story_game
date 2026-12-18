"""The admin endpoints for the image catalog and the image-generation setting."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.auth import KeycloakTokenVerifier, VerifiedCaller
from story_game.api.config import ApiSettings
from story_game.api.dependencies import require_admin
from story_game.application import RunInitiator
from story_game.application.image_catalog import (
    GetImageGenerationSetting,
    ImageCatalogData,
    ImageCatalogOperations,
    ImageLoraEntry,
    ImageModelEntry,
    ImportImageCatalog,
    ListImageCatalog,
    ListImageGenerationSettingHistory,
    PromptStyle,
    UpdateImageGenerationSetting,
    CatalogUpsertCounts,
)
from story_game.application.contracts import Failure, Success
from story_game.application.image_catalog import ImageCatalogError, ImageCatalogErrorKind
from story_game.domain import StableId
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import (
    ISSUER,
    _FakeJwksClient,
    _token,
    _token_with_roles,
)
from tests.application.test_image_setting_operations import FakeSettingStore

URL = "/api/v1/admin/image"
ADMIN = VerifiedCaller(
    RunInitiator("http://keycloak.test/realms/story-game", "admin-1"),
    frozenset({"admin"}),
    "testadmin",
)
MODEL = ImageModelEntry("m.modal", "M", "m", PromptStyle.TAGS, lora_kind="sdxl", capabilities=("sdxl_refine",))
LORA = ImageLoraEntry("a.safetensors", "A", "sdxl", 0.8, ("m.modal",), trigger_words=("hat",))


class FakeCatalogStore:
    def __init__(self) -> None:
        self.models: tuple = ()
        self.loras: tuple = ()

    def upsert(self, data, now):
        self.models, self.loras = data.models, data.loras
        return CatalogUpsertCounts(len(data.models), 0, len(data.loras), 0)

    def list_models(self):
        return self.models

    def list_loras(self):
        return self.loras


class FakeParser:
    def parse(self, text):
        if text == "broken":
            return Failure(ImageCatalogError(ImageCatalogErrorKind.INVALID_DOCUMENT, "kaputt"))
        return Success(ImageCatalogData((MODEL,), (LORA,)))


def _operations() -> ImageCatalogOperations:
    catalog, settings = FakeCatalogStore(), FakeSettingStore()
    clock = lambda: datetime.now(UTC)  # noqa: E731
    return ImageCatalogOperations(
        import_catalog=ImportImageCatalog(FakeParser(), catalog, clock),
        list=ListImageCatalog(catalog),
        get_setting=GetImageGenerationSetting(settings),
        update_setting=UpdateImageGenerationSetting(catalog, settings, settings, StableId.new, clock),
        setting_history=ListImageGenerationSettingHistory(settings),
    )


def _app(operations: ImageCatalogOperations | None):  # type: ignore[no-untyped-def]
    dependencies = replace(build_dependencies(MemoryGameStore()), image_catalog=operations)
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


def _import(admin: TestClient):  # type: ignore[no-untyped-def]
    return admin.post(f"{URL}/catalog/import", json={"toml": "ok"})


def test_the_import_reports_counts_and_the_catalog_lists_the_entries(admin: TestClient) -> None:
    imported = _import(admin)

    assert imported.status_code == 200
    assert imported.json() == {
        "models_added": 1,
        "models_updated": 0,
        "loras_added": 1,
        "loras_updated": 0,
        "skipped": [],
    }
    catalog = admin.get(f"{URL}/catalog").json()
    assert catalog["models"][0]["key"] == "m.modal"
    assert catalog["models"][0]["prompt_style"] == "tags"
    assert catalog["loras"][0]["trigger_words"] == ["hat"]


def test_an_invalid_catalog_file_is_a_422(admin: TestClient) -> None:
    response = admin.post(f"{URL}/catalog/import", json={"toml": "broken"})

    assert response.status_code == 422
    assert response.json()["error"] == "invalid_image_catalog"


def test_an_empty_or_oversized_upload_is_rejected(admin: TestClient) -> None:
    assert admin.post(f"{URL}/catalog/import", json={"toml": ""}).status_code == 422
    assert admin.post(f"{URL}/catalog/import", json={"toml": "x" * 1_048_577}).status_code == 422


def test_there_is_no_setting_until_one_is_saved(admin: TestClient) -> None:
    response = admin.get(f"{URL}/setting")

    assert response.status_code == 200
    assert response.json() == {"setting": None}


def test_a_saved_setting_is_active_and_listed_in_the_history(admin: TestClient) -> None:
    _import(admin)
    body = {
        "model_key": "m.modal",
        "loras": [{"file": "a.safetensors", "weight": 1.0, "trigger_words": ["hat"]}],
        "negative_prompt": " bad ",
    }

    saved = admin.put(f"{URL}/setting", json=body)

    assert saved.status_code == 200
    assert saved.json()["negative_prompt"] == "bad"
    assert saved.json()["loras"] == [{"file": "a.safetensors", "weight": 1.0, "trigger_words": ["hat"]}]
    assert saved.json()["created_by"] == "testadmin"
    assert admin.get(f"{URL}/setting").json()["setting"]["version_id"] == saved.json()["version_id"]
    admin.put(f"{URL}/setting", json={**body, "refine_strength": 0.5})
    history = admin.get(f"{URL}/setting/history").json()["versions"]
    assert [v["is_active"] for v in history] == [True, False]


@pytest.mark.parametrize(
    "body,code",
    [
        ({"model_key": "nope.modal"}, "image_setting_unknown_model"),
        ({"model_key": "m.modal", "loras": [{"file": "zz.safetensors", "weight": 1}]}, "image_setting_unknown_lora"),
        ({"model_key": "m.modal", "loras": [{"file": "a.safetensors", "weight": 5}]}, "image_setting_weight_out_of_range"),
        (
            {"model_key": "m.modal", "loras": [{"file": "a.safetensors", "weight": 1, "trigger_words": ["dog"]}]},
            "image_setting_unknown_trigger_word",
        ),
        ({"model_key": "m.modal", "refine_enabled": True}, "image_setting_invalid_refine"),
    ],
)
def test_rule_violations_are_a_422_with_their_kind(admin: TestClient, body, code) -> None:
    _import(admin)

    response = admin.put(f"{URL}/setting", json=body)

    assert response.status_code == 422
    assert response.json()["error"] == code


def test_without_the_operations_the_endpoints_answer_503() -> None:
    app = _app(None)
    app.dependency_overrides[require_admin] = lambda: ADMIN
    with TestClient(app) as client:
        assert client.get(f"{URL}/catalog").status_code == 503


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", f"{URL}/catalog", None),
        ("POST", f"{URL}/catalog/import", {"toml": "ok"}),
        ("GET", f"{URL}/setting", None),
        ("PUT", f"{URL}/setting", {"model_key": "m.modal"}),
        ("GET", f"{URL}/setting/history", None),
    ],
)
def test_the_endpoints_require_the_admin_role(
    secured: TestClient, method: str, path: str, body: dict[str, Any] | None
) -> None:
    def call(token: str | None) -> int:
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        return secured.request(method, path, json=body, headers=headers).status_code

    assert call(None) == 401
    assert call(_token()) == 403
    assert call(_token_with_roles(["offline_access"])) == 403
    assert call(_token_with_roles(["admin"])) in (200, 422)
