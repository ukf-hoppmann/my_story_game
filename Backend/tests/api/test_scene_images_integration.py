"""The whole scene-image flow through the real composition root.

Real FastAPI app, real PostgreSQL, real HTTP clients — only the outside
world is a local stand-in: one tiny HTTP server plays both the LLM provider
(OpenAI-compatible chat) and Modal (generate + models). Needs a database
(``STORY_GAME_POSTGRES_DSN``) and is skipped without one.
"""

from __future__ import annotations

import base64
import json
import threading
from dataclasses import replace
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from story_game.api import create_app  # noqa: E402
from story_game.api.config import ApiSettings  # noqa: E402
from story_game.application.authentication import VerifiedCaller  # noqa: E402
from story_game.api.dependencies import get_current_initiator, require_admin  # noqa: E402
from story_game.application import RunInitiator  # noqa: E402
from story_game.domain import StoryInitialization, StoryState  # noqa: E402
from story_game.utils.logging.settings import LoggingSettings  # noqa: E402
from story_game.infrastructure.persistence.postgres import PostgresGameStore  # noqa: E402
from tests.ids import sid  # noqa: E402
from tests.persistence.model_settings_isolation import (  # noqa: E402
    parked_image_control,
    parked_model_settings,
)
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    POSTGRES_DSN,
    initial,
    postgres_store,
)

PROMPT_ROOT = Path(__file__).resolve().parents[2] / "prompts"
PNG = b"\x89PNG-from-modal"
ISSUER = "https://identity.example/realms/story"


class FakeOutside(BaseHTTPRequestHandler):
    requests: list[tuple[str, str, dict, dict]] = []
    generate_status = 200

    def log_message(self, *args) -> None:
        pass

    def _body(self) -> dict:
        length = int(self.headers.get("content-length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def _send(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:  # noqa: N802
        body = self._body()
        FakeOutside.requests.append((self.command, self.path, dict(self.headers), body))
        if self.path.endswith("/chat/completions"):
            reply = {
                "choices": [
                    {"message": {"content": "A warm tavern, fire."}, "finish_reason": "stop"}
                ]
            }
            self._send(200, json.dumps(reply).encode(), "application/json")
        elif self.path == "/generate" and FakeOutside.generate_status != 200:
            self._send(FakeOutside.generate_status, b"boom", "text/plain")
        elif self.path in ("/generate", "/studio/generate"):
            self._send(200, PNG, "image/png")
        else:
            self._send(404, b"", "text/plain")

    def do_GET(self) -> None:  # noqa: N802
        FakeOutside.requests.append((self.command, self.path, dict(self.headers), {}))
        if self.path == "/models":
            listing = [
                {"name": "z-image-turbo", "downloaded": True},
                {"name": "juggernaut-xl-ragnarok", "kind": "sdxl", "downloaded": True},
            ]
            self._send(200, json.dumps(listing).encode(), "application/json")
        else:
            self._send(404, b"", "text/plain")


@pytest.fixture
def outside():
    FakeOutside.requests = []
    FakeOutside.generate_status = 200
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOutside)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def write_configuration(tmp_path: Path, base: str, *, enabled: bool) -> ApiSettings:
    (tmp_path / "app.toml").write_text(
        f"""
[scene_image]
enabled = {str(enabled).lower()}
turn_window = 2
refine = true
refine_strength = 0.5

[scene_image.modal]
url = "{base}"
control_url = "{base}"
model = "z-image-turbo"
timeout_seconds = 10
""",
        encoding="utf-8",
    )
    (tmp_path / "scene_image.secrets.toml").write_text(
        '[modal]\nkey = "wk-test"\nsecret = "ws-test"\n', encoding="utf-8"
    )
    models = "".join(
        f'[[models]]\nid = "m.{task}"\ntask = "{task}"\nprovider_id = "lmstudio"\n'
        f'model_id = "local-{task}"\n\n'
        for task in ("story", "extraction", "summary", "scene_image")
    )
    refs = "".join(f'{task} = "m.{task}"\n' for task in ("story", "extraction", "summary", "scene_image"))
    options = "".join(
        f"[generation_options.{task}]\ntemperature = 0.5\n\n"
        for task in ("story", "extraction", "summary", "scene_image")
    )
    (tmp_path / "llm.toml").write_text(
        f'[providers.lmstudio]\nbase_url = "{base}/v1"\ntimeout_seconds = 10\n\n'
        f"[task_models]\n{refs}\n{options}{models}",
        encoding="utf-8",
    )
    return ApiSettings(
        postgres_dsn=POSTGRES_DSN,
        auth_client_secret="test",
        prompt_root=str(PROMPT_ROOT),
        config_path=str(tmp_path / "app.toml"),
        llm_config_path=str(tmp_path / "llm.toml"),
    )


@pytest.fixture(autouse=True)
def isolated_model_settings(postgres_store):  # noqa: F811
    """The app seeds ``llm_task_settings`` from this test's own ``llm.toml``."""
    with parked_model_settings(postgres_store[1]), parked_image_control(postgres_store[1]):
        yield


@pytest.fixture
def run_id(postgres_store):  # noqa: F811
    game_store: PostgresGameStore = postgres_store[0]
    run, state = initial(sid("integration-seed"))
    new_id = sid(f"integration-run-{datetime.now(UTC).timestamp()}")
    story = StoryState(
        initialization=StoryInitialization(
            "Eine Taverne im Regen.", "Maren sitzt am Feuer der Taverne.", datetime.now(UTC)
        )
    )
    game_store.create(replace(run, id=new_id), replace(state, run_id=new_id, story=story))
    return new_id


def client_for(settings: ApiSettings) -> TestClient:
    app = create_app(settings=settings, logging_settings=LoggingSettings(file_path=None))
    app.dependency_overrides[get_current_initiator] = lambda: RunInitiator(ISSUER, "user-1")
    return TestClient(app)


def test_an_image_flows_from_the_button_to_stored_bytes(tmp_path, outside, run_id) -> None:
    with client_for(write_configuration(tmp_path, outside, enabled=True)) as client:
        capabilities = client.get("/api/v1/scene-images/capabilities").json()
        created = client.post(f"/api/v1/runs/{run_id}/scene-images")
        base = f"/api/v1/runs/{run_id}/scene-images/{created.json()['image_id']}"
        loaded = client.get(base).json()
        content = client.get(f"{base}/content")
        listed = client.get(f"/api/v1/runs/{run_id}/scene-images").json()["images"]

    assert capabilities == {"enabled": True, "turn_window": 2}
    assert created.status_code == 202
    assert loaded["status"] == "ready", loaded
    assert loaded["prompt"] == "A warm tavern, fire."
    assert loaded["compact_prompt"] == "A warm tavern, fire."
    assert content.status_code == 200 and content.content == PNG
    assert [image["image_id"] for image in listed] == [loaded["image_id"]]

    generate_calls = [r for r in FakeOutside.requests if r[1] == "/generate"]
    assert len(generate_calls) == 2  # first stage, then the refine stage
    assert {k.lower(): v for k, v in generate_calls[0][2].items()}["authorization"] == "Bearer wk-test.ws-test"
    assert generate_calls[0][3]["model"] == "z-image-turbo"
    assert base64.b64decode(generate_calls[1][3]["image"]) == PNG
    assert generate_calls[1][3]["image_strength"] == 0.5
    chat_calls = [r for r in FakeOutside.requests if r[1].endswith("/chat/completions")]
    assert len(chat_calls) == 2  # detailed prompt, then the compact prompt


def test_a_disabled_feature_never_contacts_the_outside_world(tmp_path, outside, run_id) -> None:
    with client_for(write_configuration(tmp_path, outside, enabled=False)) as client:
        capabilities = client.get("/api/v1/scene-images/capabilities").json()
        created = client.post(f"/api/v1/runs/{run_id}/scene-images")

    assert capabilities["enabled"] is False
    assert created.status_code == 409
    assert created.json()["error"] == "scene_image_disabled"
    assert FakeOutside.requests == []


# --- Steuerung durch den Admin: Katalog, Einstellung, Direktiven, Plan -------------------

CATALOG_TOML = """
[template."tag.modal"]
name = "Tag Model"
kind = "t2i"
adapter = "modal"
adapter_name = "tag-model"
prompt_style = "style.sdxl"
defaults = { steps = 30, guidance = 5.0 }
capabilities = { sdxl_refine = "" }
lora_kind = "sdxl"

[template."sentence.modal"]
name = "Sentence Model"
kind = "t2i"
adapter = "modal"
adapter_name = "sentence-model"
prompt_style = "style.qwen-image"
defaults = { steps = 8, guidance = 0.0 }
lora_kind = "flow"

[lora."light.safetensors"]
label = "Light"
kind = "flow"
strength = 0.9
min_strength = 0.2
max_strength = 1.5
trigger_words = ["warm light"]
models = ["sentence.modal"]

[lora."paper.safetensors"]
label = "Paper"
kind = "flow"
strength = 1.0
trigger_words = ["paper cut"]
models = ["sentence.modal"]

[lora."ink.safetensors"]
label = "Ink"
kind = "sdxl"
strength = 0.7
trigger_words = ["ink"]
models = ["tag.modal"]
"""

ADMIN_CALLER = VerifiedCaller(RunInitiator(ISSUER, "admin-1"), frozenset({"admin"}), "testadmin")


def admin_client(settings: ApiSettings) -> TestClient:
    client = client_for(settings)
    client.app.dependency_overrides[require_admin] = lambda: ADMIN_CALLER
    return client


def import_catalog(client: TestClient, toml: str = CATALOG_TOML) -> None:
    response = client.post("/api/v1/admin/image/catalog/import", json={"toml": toml})
    assert response.status_code == 200, response.text


def put_setting(client: TestClient, **fields) -> None:
    body = {"model_key": "sentence.modal", "loras": [], "refine_enabled": False} | fields
    response = client.put("/api/v1/admin/image/setting", json=body)
    assert response.status_code == 200, response.text


def put_directive(client: TestClient, key: str, text: str) -> None:
    response = client.put(
        "/api/v1/admin/prompts", json={"kind": "directive", "key": key, "text": text}
    )
    assert response.status_code == 200, response.text


def generate_image(client: TestClient, run_id) -> dict:
    created = client.post(f"/api/v1/runs/{run_id}/scene-images")
    assert created.status_code == 202, created.text
    return client.get(f"/api/v1/runs/{run_id}/scene-images/{created.json()['image_id']}").json()


def chat_calls() -> list[dict]:
    return [r[3] for r in FakeOutside.requests if r[1].endswith("/chat/completions")]


def generate_calls() -> list[dict]:
    return [r[3] for r in FakeOutside.requests if r[1] == "/generate"]


def test_a_sentence_model_with_loras_carries_the_admin_choices_through(
    tmp_path, outside, run_id
) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        import_catalog(client)
        put_setting(
            client,
            loras=[
                {"file": "light.safetensors", "weight": 0.9},
                {"file": "paper.safetensors", "weight": 1.0},
            ],
            negative_prompt="ugly",
        )
        put_directive(client, "image_restrictions", "Nur Personen ab 30.")
        put_directive(client, "image_additions", "Ein Labrador ist im Bild.")
        loaded = generate_image(client, run_id)

    assert loaded["status"] == "ready", loaded
    assert loaded["model"] == "sentence-model"
    assert loaded["prompt_style"] == "sentences"
    assert [(lora["file"], lora["weight"]) for lora in loaded["loras"]] == [
        ("light.safetensors", 0.9),
        ("paper.safetensors", 1.0),
    ]
    assert loaded["refine"] is False
    assert loaded["prompt"] == "warm light, paper cut. A warm tavern, fire."
    (chat,) = chat_calls()
    system = " ".join(m["content"] for m in chat["messages"] if m["role"] == "system")
    assert "Nur Personen ab 30." in system
    assert "Ein Labrador ist im Bild." in system
    assert "Düster und entsättigt" in system  # the genre style of the run's genre
    (render,) = generate_calls()
    assert render["prompt"] == loaded["prompt"]
    assert render["loras"] == [
        {"file": "light.safetensors", "weight": 0.9},
        {"file": "paper.safetensors", "weight": 1.0},
    ]
    assert "negative_prompt" not in render  # guidance 0: the model ignores it


def test_a_tag_model_with_refine_uses_one_prompt_call_and_the_catalog_refine_model(
    tmp_path, outside, run_id
) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        import_catalog(client)
        put_setting(
            client,
            model_key="tag.modal",
            loras=[{"file": "ink.safetensors", "weight": 0.7}],
            refine_enabled=True,
            refine_model_key="tag.modal",
            refine_strength=0.4,
            negative_prompt="blurry",
            refine_negative_prompt="smudged",
        )
        loaded = generate_image(client, run_id)

    assert loaded["status"] == "ready", loaded
    assert loaded["prompt_style"] == "tags"
    assert loaded["refine"] is True and loaded["refine_strength"] == 0.4
    assert len(chat_calls()) == 1  # the tags prompt doubles as the refine prompt
    first, second = generate_calls()
    assert first["prompt"] == "ink, A warm tavern, fire."  # trigger words in both stages
    assert first["negative_prompt"] == "blurry"
    assert second["prompt"] == "ink, A warm tavern, fire."  # the refine prompt carries them too
    assert second["refine_model"] == "tag-model"
    assert second["negative_prompt"] == "smudged"


def test_without_a_saved_setting_the_configured_defaults_apply(tmp_path, outside, run_id) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        loaded = generate_image(client, run_id)

    assert loaded["status"] == "ready", loaded
    assert loaded["model"] == "z-image-turbo"
    assert loaded["loras"] == []
    assert loaded["prompt_style"] == "sentences"
    assert len(generate_calls()) == 2  # app.toml of this test turns refine on


def test_a_setting_that_no_longer_fits_the_catalog_is_refused_without_rendering(
    tmp_path, outside, run_id
) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        import_catalog(client)
        put_setting(client, loras=[{"file": "light.safetensors", "weight": 0.9}])
        # the catalog is re-imported and the LoRA now belongs to another model
        import_catalog(client, CATALOG_TOML.replace('models = ["sentence.modal"]', 'models = ["tag.modal"]', 1))
        response = client.post(f"/api/v1/runs/{run_id}/scene-images")

    assert response.status_code >= 400
    assert FakeOutside.requests == []


def test_a_render_error_is_kept_on_the_image(tmp_path, outside, run_id) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        import_catalog(client)
        put_setting(client)
        FakeOutside.generate_status = 500
        loaded = generate_image(client, run_id)

    assert loaded["status"] == "failed"
    assert loaded["error_message"]


# --- Mehrere Modal-Konten ----------------------------------------------------------------


def add_studio_account(tmp_path: Path, base: str) -> None:
    """A second account beside ``[modal]``; the fake plays it below ``/studio``."""
    with (tmp_path / "scene_image.secrets.toml").open("a", encoding="utf-8") as secrets:
        secrets.write(
            f'[accounts.studio]\nlabel = "Studio"\nurl = "{base}/studio"\n'
            'key = "wk-studio"\nsecret = "ws-studio"\n'
        )


def rendered_with() -> list[tuple[str, str]]:
    return [
        (path, {k.lower(): v for k, v in headers.items()}["authorization"])
        for _, path, headers, _ in FakeOutside.requests
        if path.endswith("/generate")
    ]


def test_a_new_account_can_be_selected_and_renders_the_next_image_without_a_restart(
    tmp_path, outside, run_id
) -> None:
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        before = client.get("/api/v1/admin/image/accounts").json()
        first = generate_image(client, run_id)
        with_standard = rendered_with()
        FakeOutside.requests = []

        add_studio_account(tmp_path, outside)
        selected = client.put("/api/v1/admin/image/accounts/active", json={"account_id": "studio"})
        second = generate_image(client, run_id)
        with_studio = rendered_with()

    assert before["accounts"] == [{"account_id": "standard", "label": "Standard", "editable": False, "readable": True}]
    assert before["active_account_id"] == "standard"
    assert (first["status"], second["status"]) == ("ready", "ready")
    assert with_standard == [("/generate", "Bearer wk-test.ws-test")] * 2  # both stages
    assert selected.status_code == 200, selected.text
    assert selected.json()["accounts"] == [
        {"account_id": "standard", "label": "Standard", "editable": False, "readable": True},
        {"account_id": "studio", "label": "Studio", "editable": False, "readable": True},
    ]
    assert "wk-" not in selected.text and outside not in selected.text
    assert with_studio == [("/studio/generate", "Bearer wk-studio.ws-studio")] * 2


def test_a_selected_account_that_was_removed_is_refused_without_any_call(
    tmp_path, outside, run_id
) -> None:
    settings = write_configuration(tmp_path, outside, enabled=True)
    secrets = tmp_path / "scene_image.secrets.toml"
    standard_only = secrets.read_text(encoding="utf-8")
    add_studio_account(tmp_path, outside)
    with admin_client(settings) as client:
        client.put("/api/v1/admin/image/accounts/active", json={"account_id": "studio"})
        secrets.write_text(standard_only, encoding="utf-8")
        response = client.post(f"/api/v1/runs/{run_id}/scene-images")
        view = client.get("/api/v1/admin/image/accounts").json()

    assert response.status_code == 500
    assert response.json()["error"] == "scene_image_configuration_invalid"
    assert "nicht mehr eingerichtet" in response.json()["detail"]
    assert view["active_account_id"] == "studio"
    assert FakeOutside.requests == []


def test_the_automation_rule_an_admin_saves_is_what_players_read(tmp_path, outside, run_id) -> None:
    """The rule only tells the frontend when to ask; storing it renders nothing."""
    with admin_client(write_configuration(tmp_path, outside, enabled=True)) as client:
        before = client.get("/api/v1/settings/scene-image-automation").json()
        saved = client.put(
            "/api/v1/admin/settings/scene-image-automation",
            json={"enabled": True, "every_turns": 3},
        )
        after = client.get("/api/v1/settings/scene-image-automation").json()

    assert before == {"enabled": False, "every_turns": 5}
    assert saved.status_code == 200, saved.text
    assert after == {"enabled": True, "every_turns": 3}
    assert FakeOutside.requests == []
