"""The admin endpoints for the account that renders new scene images."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.auth import KeycloakTokenVerifier, VerifiedCaller
from story_game.api.config import ApiSettings
from story_game.api.dependencies import require_admin
from story_game.application import RunInitiator
from story_game.application.image_accounts import (
    CheckImageAccount,
    CreateImageAccount,
    GetImageAccounts,
    ImageAccountCheck,
    ImageAccountDetails,
    ImageAccountDirectoryError,
    ImageAccountKeyMissingError,
    ImageAccountOperations,
    ImageAccountStoreError,
    ImageAccountUnreadableError,
    SelectImageAccount,
    UpdateImageAccount,
)
from story_game.infrastructure.image import ModalAccountVault
from tests.api.test_api import MemoryGameStore, build_dependencies
from tests.api.test_authentication import ISSUER, _FakeJwksClient, _token
from tests.application.image_account_double import (
    PRIVATE,
    STUDIO,
    FixedProbe,
    InMemorySealedRows,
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
    {"account_id": "privat", "label": "Privat", "editable": False, "readable": True},
    {"account_id": "studio", "label": "Studio", "editable": False, "readable": True},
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
def rows() -> InMemorySealedRows:
    return InMemorySealedRows()


@pytest.fixture
def vault(rows: InMemorySealedRows) -> ModalAccountVault:
    key = Fernet.generate_key().decode()
    return ModalAccountVault(rows, lambda: key)


@pytest.fixture
def probe() -> FixedProbe:
    return FixedProbe()


@pytest.fixture
def operations(
    directory: InMemoryImageAccountDirectory,
    store: InMemoryImageAccountSelectionStore,
    vault: ModalAccountVault,
    probe: FixedProbe,
) -> ImageAccountOperations:
    return ImageAccountOperations(
        get=GetImageAccounts(directory, store),
        select=SelectImageAccount(directory, store, now=lambda: NOW),
        create=CreateImageAccount(vault, directory, store, probe, new_id=lambda: "ui-1"),
        update=UpdateImageAccount(vault, directory, store, probe),
        check=CheckImageAccount(directory, probe),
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
        "can_edit": False,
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


NEW = {"label": "Neu", "url": "https://neu.modal.run/", "key": "wk-neu", "secret": "ws-neu"}


def test_an_admin_enters_an_account_and_gets_its_check_without_the_token(
    admin: TestClient, rows: InMemorySealedRows, vault: ModalAccountVault
) -> None:
    response = admin.post(URL, json=NEW)

    assert response.status_code == 201
    assert response.json()["account_id"] == "ui-1"
    assert response.json()["check"] == "valid"
    assert "wk-neu" not in response.text and "neu.modal.run" not in response.text
    assert b"ws-neu" not in rows.rows["ui-1"][1]
    account = vault.load_accounts()[0]
    assert account.url == "https://neu.modal.run"
    assert account.credentials.bearer == "wk-neu.ws-neu"


def test_a_change_keeps_what_is_left_empty(
    admin: TestClient, vault: ModalAccountVault
) -> None:
    admin.post(URL, json=NEW)

    response = admin.put(f"{URL}/ui-1", json={"label": "Umbenannt", "secret": "ws-2", "key": ""})

    assert response.status_code == 200
    account = vault.load_accounts()[0]
    assert (account.label, account.url) == ("Umbenannt", "https://neu.modal.run")
    assert account.credentials.bearer == "wk-neu.ws-2"


@pytest.mark.parametrize(
    "payload",
    [
        {**NEW, "label": " "},
        {**NEW, "url": "http://neu.modal.run"},
        {**NEW, "secret": ""},
        {**NEW, "key": "wk neu"},
    ],
)
def test_incomplete_or_wrong_data_is_refused(
    admin: TestClient, rows: InMemorySealedRows, payload: dict[str, str]
) -> None:
    response = admin.post(URL, json=payload)

    assert response.status_code == 422
    assert response.json()["error"] == "image_account_invalid"
    assert rows.rows == {}


def test_a_new_address_needs_the_token_again(admin: TestClient) -> None:
    admin.post(URL, json=NEW)

    response = admin.put(f"{URL}/ui-1", json={"label": "Neu", "url": "https://fremd.example"})

    assert response.status_code == 422


def test_an_account_from_the_file_cannot_be_changed(admin: TestClient) -> None:
    response = admin.put(f"{URL}/privat", json={"label": "Anders"})

    assert response.status_code == 422
    assert response.json()["error"] == "image_account_unknown"


def test_an_account_is_checked_on_request(admin: TestClient, probe: FixedProbe) -> None:
    probe.answer = ImageAccountCheck.REJECTED

    assert admin.post(f"{URL}/studio/check").json() == {"status": "rejected"}
    assert admin.post(f"{URL}/fehlt/check").status_code == 422


def test_without_a_server_key_nothing_is_stored(rows: InMemorySealedRows) -> None:
    with pytest.raises(ImageAccountKeyMissingError):
        ModalAccountVault(rows, lambda: None).create(
            "ui-1", ImageAccountDetails("Neu", "https://a.example", "k", "s")
        )
    assert rows.rows == {}


def test_after_a_key_change_the_account_is_marked_unreadable(
    rows: InMemorySealedRows, vault: ModalAccountVault
) -> None:
    vault.create("ui-1", ImageAccountDetails("Neu", "https://a.example", "k", "s"))
    changed = Fernet.generate_key().decode()
    other = ModalAccountVault(rows, lambda: changed)

    assert other.load_accounts()[0].readable is False
    with pytest.raises(ImageAccountUnreadableError):
        other.update("ui-1", ImageAccountDetails("Neu"))
