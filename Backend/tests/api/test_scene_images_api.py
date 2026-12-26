from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from story_game.api.dependencies import get_current_initiator
from story_game.application import Failure, RunInitiator, Success
from story_game.application.llm import (
    CompactImagePromptResolver,
    SceneImageGenreStyleResolver,
    SceneImagePromptResolver,
    SceneImagePromptText,
)
from story_game.application.game_state import LoadGame
from story_game.application.ports import GameStateStoreError
from story_game.application.scene_image import (
    CompactImagePrompt,
    ComposeImagePrompt,
    ArchiveSceneImage,
    GenerateSceneImage,
    ImageGenError,
    ImageGenErrorKind,
    ListSceneImages,
    LoadSceneImage,
    LoadSceneImageContent,
    ReadSceneImageCapabilities,
    RenderImage,
    RenderedImage,
    ResolveImageGenerationPlan,
    SceneImageContent,
    SceneImageDefaults,
    WriteDetailedImagePrompt,
    SceneImageOperations,
    SceneImageRecord,
    SceneImageStatus,
    SceneImageStoreError,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.api.llm_doubles import FakeGenerationConfigurationResolver
from tests.api.test_api import (  # noqa: F401 - reused helpers and fixtures
    DEV_ISSUER,
    DEV_SUBJECT,
    MemoryGameStore,
    build_dependencies,
    play_turn_and_wait,
    dev_identity_app,
    start_draft_run,
    store,
)
from tests.application.image_account_double import (
    PRIVATE,
    InMemoryImageAccountDirectory,
    InMemoryImageAccountSelectionStore,
)
from tests.ids import sid
from story_game.application.scene_image.request_scene_image import build_request_scene_image

PROMPT_ROOT = Path(__file__).resolve().parents[2] / "prompts"
NOW = datetime(2026, 10, 4, 12, tzinfo=UTC)
DEFAULTS = SceneImageDefaults(
    model="z-image-turbo", refine_model="juggernaut-xl-ragnarok", refine=False
)


class MemoryImageStore:
    def __init__(self) -> None:
        self.records: dict = {}
        self.contents: dict = {}
        self.archived: set = set()

    def archive(self, image_id, archived_at):
        self.archived.add(image_id)

    def create_pending(self, image):
        plan = image.plan
        refine = plan.refine
        record = SceneImageRecord(
            image.image_id, image.run_id, image.turn_sequence, SceneImageStatus.PENDING,
            plan.model, refine is not None, None if refine is None else refine.model,
            0.35 if refine is None else refine.strength, plan.width, plan.height, plan.seed,
            image.created_at, prompt_style=plan.prompt_style, loras=plan.loras,
            negative_prompt=plan.negative_prompt,
        )
        self.records[image.image_id] = record
        return record

    def find_active(self, run_id, turn_sequence, *, created_after):
        return next(
            (
                r for r in self.records.values()
                if r.run_id == run_id and r.turn_sequence == turn_sequence
                and r.status is SceneImageStatus.PENDING and r.created_at > created_after
            ),
            None,
        )

    def save_prompts(self, image_id, prompt, compact_prompt):
        self.records[image_id] = replace(
            self.records[image_id], prompt=prompt, compact_prompt=compact_prompt
        )

    def complete(self, image_id, content, completed_at):
        self.contents[image_id] = content
        self.records[image_id] = replace(
            self.records[image_id], status=SceneImageStatus.READY, completed_at=completed_at
        )

    def fail(self, image_id, message, completed_at):
        self.records[image_id] = replace(
            self.records[image_id],
            status=SceneImageStatus.FAILED,
            error_message=message,
            completed_at=completed_at,
        )

    def get(self, run_id, image_id):
        record = None if image_id in self.archived else self.records.get(image_id)
        return record if record and record.run_id == run_id else None

    def list_for_run(self, run_id, limit):
        return tuple(r for r in self.records.values() if self.get(run_id, r.image_id))

    def load_content(self, run_id, image_id):
        return self.contents.get(image_id) if self.get(run_id, image_id) else None


class PromptWriter:
    def write(self, call):
        return Success(SceneImagePromptText("A tavern at night."))


class Compactor:
    def compact(self, call):
        return Success(SceneImagePromptText("tavern, night"))


class Renderer:
    def __init__(self, fail=False) -> None:
        self.fail = fail

    def render(self, request):
        if self.fail:
            return Failure(ImageGenError(ImageGenErrorKind.UNAVAILABLE, "Modal ist nicht erreichbar."))
        return Success(RenderedImage(b"\x89PNG-bytes", "image/png"))


class NoSetting:
    def active(self):
        return None


class EmptyCatalog:
    def list_models(self):
        return ()

    def list_loras(self):
        return ()


def scene_operations(game_store, image_store, renderer, defaults=DEFAULTS) -> SceneImageOperations:
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)
    counter = iter(range(1, 100))
    return SceneImageOperations(
        request=build_request_scene_image(
            LoadGame(game_store, game_store),
            image_store,
            ResolveImageGenerationPlan(
                NoSetting(),
                EmptyCatalog(),
                defaults,
                InMemoryImageAccountDirectory(PRIVATE),
                InMemoryImageAccountSelectionStore(),
            ),
            defaults,
            new_id=lambda: sid(f"api-image-{next(counter)}"),
            new_seed=lambda: 7,
            now=lambda: NOW,
            active_window=timedelta(minutes=15),
        ),
        generate=GenerateSceneImage(
            ComposeImagePrompt(
                SceneImagePromptResolver(catalog),
                CompactImagePromptResolver(catalog),
                SceneImageGenreStyleResolver(catalog),
                FakeGenerationConfigurationResolver(),
                WriteDetailedImagePrompt(PromptWriter()),
                CompactImagePrompt(Compactor(), 60),
                60,
            ),
            RenderImage(renderer),
            image_store,
            now=lambda: NOW,
        ),
        list=ListSceneImages(game_store, image_store),
        load=LoadSceneImage(game_store, image_store),
        content=LoadSceneImageContent(game_store, image_store),
        capabilities=ReadSceneImageCapabilities(defaults),
        archive=ArchiveSceneImage(
            game_store, image_store, image_store, now=lambda: NOW, active_window=timedelta(minutes=15)
        ),
    )


@pytest.fixture
def image_store() -> MemoryImageStore:
    return MemoryImageStore()


@pytest.fixture
def enabled_client(store, image_store):  # noqa: F811
    dependencies = replace(
        build_dependencies(store), scene_images=scene_operations(store, image_store, Renderer())
    )
    with TestClient(dev_identity_app(dependencies)) as client:
        yield client


@pytest.fixture
def disabled_client(store):  # noqa: F811
    with TestClient(dev_identity_app(build_dependencies(store))) as client:
        yield client


def active_run(client: TestClient) -> str:
    draft = start_draft_run(client)
    active = client.post(f"/api/v1/runs/{draft['game_run']['id']}/playthroughs").json()
    return active["game_run"]["id"]


def test_the_feature_reports_itself_disabled_and_rejects_every_call(
    disabled_client: TestClient,
) -> None:
    run_id = active_run(disabled_client)
    image_id = sid("any")

    assert disabled_client.get("/api/v1/scene-images/capabilities").json() == {
        "enabled": False,
        "turn_window": None,
    }
    for response in (
        disabled_client.post(f"/api/v1/runs/{run_id}/scene-images"),
        disabled_client.get(f"/api/v1/runs/{run_id}/scene-images"),
        disabled_client.get(f"/api/v1/runs/{run_id}/scene-images/{image_id}"),
        disabled_client.get(f"/api/v1/runs/{run_id}/scene-images/{image_id}/content"),
        disabled_client.delete(f"/api/v1/runs/{run_id}/scene-images/{image_id}"),
    ):
        assert response.status_code == 409
        assert response.json()["error"] == "scene_image_disabled"


def test_capabilities_only_say_that_images_are_on_and_the_turn_window(
    enabled_client: TestClient,
) -> None:
    assert enabled_client.get("/api/v1/scene-images/capabilities").json() == {
        "enabled": True,
        "turn_window": 3,
    }


def test_an_image_is_generated_listed_and_downloaded(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)
    play_turn_and_wait(enabled_client, run_id)

    created = enabled_client.post(f"/api/v1/runs/{run_id}/scene-images")

    assert created.status_code == 202
    image = created.json()
    assert image["status"] == "pending"
    assert image["turn_sequence"] == 1 and image["seed"] == 7
    base = f"/api/v1/runs/{run_id}/scene-images"
    loaded = enabled_client.get(f"{base}/{image['image_id']}").json()
    assert loaded["status"] == "ready"
    assert loaded["prompt"] == "A tavern at night."
    assert [item["image_id"] for item in enabled_client.get(base).json()["images"]] == [
        image["image_id"]
    ]
    content = enabled_client.get(f"{base}/{image['image_id']}/content")
    assert content.status_code == 200
    assert content.headers["content-type"] == "image/png"
    assert content.content == b"\x89PNG-bytes"


def test_an_image_can_be_requested_for_a_past_turn(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)
    play_turn_and_wait(enabled_client, run_id)
    play_turn_and_wait(enabled_client, run_id, "Ich gehe hinein.")

    past = enabled_client.post(
        f"/api/v1/runs/{run_id}/scene-images", json={"turn_sequence": 1}
    )
    latest = enabled_client.post(f"/api/v1/runs/{run_id}/scene-images")

    assert past.status_code == 202
    assert past.json()["turn_sequence"] == 1
    assert latest.json()["turn_sequence"] == 2


def test_an_unknown_turn_sequence_is_a_404(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)
    play_turn_and_wait(enabled_client, run_id)

    response = enabled_client.post(
        f"/api/v1/runs/{run_id}/scene-images", json={"turn_sequence": 9}
    )

    assert response.status_code == 404


def test_a_body_cannot_change_the_plan_and_the_response_describes_it(
    enabled_client: TestClient,
) -> None:
    run_id = active_run(enabled_client)

    created = enabled_client.post(
        f"/api/v1/runs/{run_id}/scene-images",
        json={"model": "other-model", "refine": True, "refine_strength": 0.5},
    ).json()

    assert (created["model"], created["refine"]) == ("z-image-turbo", False)
    assert created["prompt_style"] == "sentences"
    assert created["loras"] == []


def test_the_default_refine_adds_a_compact_prompt(store, image_store) -> None:  # noqa: F811
    from dataclasses import replace as _replace

    dependencies = replace(
        build_dependencies(store),
        scene_images=scene_operations(
            store, image_store, Renderer(), _replace(DEFAULTS, refine=True, refine_strength=0.5)
        ),
    )
    with TestClient(dev_identity_app(dependencies)) as client:
        run_id = active_run(client)
        created = client.post(f"/api/v1/runs/{run_id}/scene-images").json()
        loaded = client.get(f"/api/v1/runs/{run_id}/scene-images/{created['image_id']}").json()

    assert (created["refine"], created["refine_strength"]) == (True, 0.5)
    assert loaded["compact_prompt"] == "tavern, night"


def test_a_render_failure_is_readable_on_the_image(store, image_store) -> None:  # noqa: F811
    dependencies = replace(
        build_dependencies(store),
        scene_images=scene_operations(store, image_store, Renderer(fail=True)),
    )
    with TestClient(dev_identity_app(dependencies)) as client:
        run_id = active_run(client)
        created = client.post(f"/api/v1/runs/{run_id}/scene-images")
        base = f"/api/v1/runs/{run_id}/scene-images/{created.json()['image_id']}"

        loaded = client.get(base).json()
        content = client.get(f"{base}/content")

    assert created.status_code == 202
    assert loaded["status"] == "failed"
    assert "nicht erreichbar" in loaded["error_message"]
    assert content.status_code == 404


def test_an_unknown_run_and_an_unknown_image_are_not_found(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)

    assert enabled_client.post(f"/api/v1/runs/{sid('missing')}/scene-images").status_code == 404
    unknown = enabled_client.get(f"/api/v1/runs/{run_id}/scene-images/{sid('missing')}")
    assert unknown.status_code == 404
    assert unknown.json()["error"] == "not_found"


def test_openapi_describes_the_scene_image_endpoints(enabled_client: TestClient) -> None:
    paths = enabled_client.get("/openapi.json").json()["paths"]

    assert paths["/api/v1/scene-images/capabilities"]["get"]
    assert paths["/api/v1/runs/{run_id}/scene-images"]["post"]["responses"]["202"]
    assert paths["/api/v1/runs/{run_id}/scene-images/{image_id}/content"]["get"]
    assert paths["/api/v1/runs/{run_id}/scene-images/{image_id}"]["delete"]["responses"]["204"]


def test_an_image_is_moved_to_the_trash_and_disappears(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)
    play_turn_and_wait(enabled_client, run_id)
    image = enabled_client.post(f"/api/v1/runs/{run_id}/scene-images").json()
    base = f"/api/v1/runs/{run_id}/scene-images"

    removed = enabled_client.delete(f"{base}/{image['image_id']}")

    assert removed.status_code == 204
    assert enabled_client.get(base).json() == {"images": []}
    assert enabled_client.get(f"{base}/{image['image_id']}").status_code == 404
    assert enabled_client.get(f"{base}/{image['image_id']}/content").status_code == 404
    assert enabled_client.delete(f"{base}/{image['image_id']}").status_code == 404


def test_deleting_an_unknown_image_is_not_found(enabled_client: TestClient) -> None:
    run_id = active_run(enabled_client)

    response = enabled_client.delete(f"/api/v1/runs/{run_id}/scene-images/{sid('missing')}")

    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_an_image_still_being_generated_cannot_be_deleted(
    enabled_client: TestClient, image_store: MemoryImageStore
) -> None:
    run_id = active_run(enabled_client)
    play_turn_and_wait(enabled_client, run_id)
    image = enabled_client.post(f"/api/v1/runs/{run_id}/scene-images").json()
    record = image_store.records[next(iter(image_store.records))]
    image_store.records[record.image_id] = replace(record, status=SceneImageStatus.PENDING)

    response = enabled_client.delete(f"/api/v1/runs/{run_id}/scene-images/{image['image_id']}")

    assert response.status_code == 409
    assert response.json()["error"] == "scene_image_in_progress"
    assert image_store.archived == set()


# --- access: the four endpoints that read or archive an image -------------


def finished_image(client: TestClient) -> tuple[str, str]:
    run_id = active_run(client)
    play_turn_and_wait(client, run_id)
    created = client.post(f"/api/v1/runs/{run_id}/scene-images")
    return run_id, created.json()["image_id"]


def image_answers(client: TestClient, run_id: str, image_id: str) -> list[tuple]:
    """List, load, download, delete, in this order, as status and error or count."""
    base = f"/api/v1/runs/{run_id}/scene-images"
    listed = client.get(base)
    answers: list[tuple] = [
        (listed.status_code, len(listed.json()["images"]))
        if listed.status_code == 200
        else (listed.status_code, listed.json()["error"])
    ]
    for response in (
        client.get(f"{base}/{image_id}"),
        client.get(f"{base}/{image_id}/content"),
        client.delete(f"{base}/{image_id}"),
    ):
        ok = response.status_code in (200, 204)
        answers.append((response.status_code, "" if ok else response.json()["error"]))
    return answers


HIDDEN = [(200, 0), (404, "not_found"), (404, "not_found"), (404, "not_found")]


def test_a_member_reads_and_archives_an_image(enabled_client: TestClient) -> None:
    run_id, image_id = finished_image(enabled_client)

    assert image_answers(enabled_client, run_id, image_id) == [
        (200, 1),
        (200, ""),
        (200, ""),
        (204, ""),
    ]


def test_a_non_member_learns_nothing_about_images(
    enabled_client: TestClient, image_store: MemoryImageStore
) -> None:
    run_id, image_id = finished_image(enabled_client)
    enabled_client.app.dependency_overrides[get_current_initiator] = (
        lambda: RunInitiator(DEV_ISSUER, "stranger")
    )

    assert image_answers(enabled_client, run_id, image_id) == HIDDEN
    assert not image_store.archived


def test_an_unknown_run_looks_like_a_run_without_images(
    enabled_client: TestClient, image_store: MemoryImageStore
) -> None:
    _, image_id = finished_image(enabled_client)

    assert image_answers(enabled_client, str(sid("elsewhere")), image_id) == HIDDEN
    assert not image_store.archived


def test_an_unreachable_database_is_reported_as_unavailable(
    enabled_client: TestClient,
    image_store: MemoryImageStore,
    store: MemoryGameStore,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_id, image_id = finished_image(enabled_client)

    def down(error: type[Exception]):
        def fail(*args, **kwargs):
            raise error("down")

        return fail

    monkeypatch.setattr(store, "load_run", down(GameStateStoreError))
    for method in ("get", "list_for_run", "load_content"):
        monkeypatch.setattr(image_store, method, down(SceneImageStoreError))

    assert image_answers(enabled_client, run_id, image_id) == [
        (503, "persistence_unavailable")
    ] * 4
