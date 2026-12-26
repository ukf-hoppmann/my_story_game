from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from story_game.application import Failure, RunInitiator, Success
from story_game.application.game_state import LoadGame
from story_game.application.ports import GameStateNotFoundError, GameStateStoreError
from story_game.application.image_accounts import (
    ImageAccountDirectoryError,
    ImageAccountSelection,
    ImageAccountStoreError,
)
from story_game.application.image_catalog import (
    ImageGenerationSetting,
    ImageGenerationSettingVersion,
    ImageLoraEntry,
    ImageModelEntry,
    ImageSettingStoreError,
    PromptStyle,
    SelectedLora,
)
from story_game.application.llm import (
    CompactImagePromptResolver,
    SceneImageGenreStyleResolver,
    GenerationConfiguration,
    GenerationOptions,
    GenerationTask,
    LLMError,
    LLMErrorKind,
    ModelSelection,
    SceneImagePromptResolver,
    SceneImagePromptText,
)
from story_game.application.scene_image import (
    CompactDetailedPromptRequest,
    ComposedImagePrompts,
    RenderImageRequest,
    WriteDetailedImagePromptRequest,
    CompactImagePrompt,
    ComposeImagePrompt,
    ArchiveSceneImage,
    ArchiveSceneImageRequest,
    GenerateSceneImage,
    ImageGenError,
    ImageGenErrorKind,
    ListSceneImages,
    ListSceneImagesRequest,
    LoadSceneImage,
    LoadSceneImageContent,
    LoadSceneImageContentRequest,
    LoadSceneImageRequest,
    ReadSceneImageCapabilities,
    ReadSceneImageCapabilitiesRequest,
    RenderImage,
    RenderedImage,
    RequestSceneImageRequest,
    ResolveImageGenerationPlan,
    SceneImageContent,
    SceneImageDefaults,
    SceneImageErrorKind,
    WriteDetailedImagePrompt,
    SceneImageRecord,
    SceneImageStatus,
    SceneImageStoreError,
)
from story_game.domain import (
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    StateRevision,
    StoryInitialization,
    StoryState,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w
from tests.application.image_account_double import (
    PRIVATE,
    STUDIO,
    InMemoryImageAccountDirectory,
    InMemoryImageAccountSelectionStore,
)
from tests.ids import sid
from story_game.application.scene_image.request_scene_image import build_request_scene_image

PROMPT_ROOT = Path(__file__).parents[2] / "prompts"
RUN_ID = sid("run")
INITIATOR = RunInitiator("https://identity.example/realms/story", "user-1")
OUTSIDER = RunInitiator("https://identity.example/realms/story", "user-2")
NOW = datetime(2026, 10, 4, 12, tzinfo=UTC)


class FakeGameStore:
    def __init__(self, state, by_revision=None) -> None:
        self.state = state
        self.by_revision = by_revision or {}
        self.run = GameRun(
            RUN_ID,
            "Marens Reise",
            GameRunStatus.ACTIVE,
            StateRevision(1),
            (GameRunMember(INITIATOR.issuer, INITIATOR.subject, GameRole.OWNER, (w.MAREN,)),),
            NOW,
            NOW,
        )

    def load_run(self, run_id):
        if run_id != RUN_ID:
            raise GameStateNotFoundError("missing")
        return self.run

    def load_state(self, run_id, *, revision=None):
        if revision is not None and revision in self.by_revision:
            return self.by_revision[revision]
        return self.state


class FakeImageStore:
    """Both scene-image persistence ports in memory."""

    def __init__(self) -> None:
        self.records: dict = {}
        self.contents: dict = {}
        self.saved_prompts: dict = {}
        self.archived: set = set()
        self.unavailable = False
        self.fail_on: str | None = None

    def _check(self, operation: str = "") -> None:
        if self.unavailable or (operation and self.fail_on == operation):
            raise SceneImageStoreError("down")

    def create_pending(self, image):
        self._check()
        plan = image.plan
        refine = plan.refine
        record = SceneImageRecord(
            image.image_id,
            image.run_id,
            image.turn_sequence,
            SceneImageStatus.PENDING,
            plan.model,
            refine is not None,
            None if refine is None else refine.model,
            0.35 if refine is None else refine.strength,
            plan.width,
            plan.height,
            plan.seed,
            image.created_at,
            prompt_style=plan.prompt_style,
            loras=plan.loras,
            negative_prompt=plan.negative_prompt,
            refine_negative_prompt=None if refine is None else refine.negative_prompt,
            account_id=plan.account_id,
        )
        self.records[image.image_id] = record
        return record

    def find_active(self, run_id, turn_sequence, *, created_after):
        self._check()
        for record in self.records.values():
            if (
                record.run_id == run_id
                and record.turn_sequence == turn_sequence
                and record.status is SceneImageStatus.PENDING
                and record.created_at > created_after
            ):
                return record
        return None

    def save_prompts(self, image_id, prompt, compact_prompt):
        self._check("save_prompts")
        self.saved_prompts[image_id] = (prompt, compact_prompt)
        self.records[image_id] = replace(
            self.records[image_id], prompt=prompt, compact_prompt=compact_prompt
        )

    def complete(self, image_id, content, completed_at):
        self._check("complete")
        self.contents[image_id] = content
        self.records[image_id] = replace(
            self.records[image_id], status=SceneImageStatus.READY, completed_at=completed_at
        )

    def fail(self, image_id, message, completed_at):
        self._check()
        self.records[image_id] = replace(
            self.records[image_id],
            status=SceneImageStatus.FAILED,
            error_message=message,
            completed_at=completed_at,
        )

    def archive(self, image_id, archived_at):
        self._check()
        self.archived.add(image_id)

    def get(self, run_id, image_id):
        self._check()
        record = self.records.get(image_id)
        if record is None or record.run_id != run_id:
            return None
        return None if image_id in self.archived else record

    def list_for_run(self, run_id, limit):
        self._check()
        return tuple(
            record
            for record in self.records.values()
            if record.run_id == run_id and record.image_id not in self.archived
        )[:limit]

    def load_content(self, run_id, image_id):
        self._check()
        if self.get(run_id, image_id) is None:
            return None
        return self.contents.get(image_id)


class FixedConfigurationResolver:
    def __init__(self) -> None:
        self.tasks: list = []

    def resolve(self, task):
        self.tasks.append(task)
        return Success(
            GenerationConfiguration(ModelSelection("lmstudio", "model-image"), GenerationOptions())
        )


class FakePromptWriter:
    def __init__(self, result=None) -> None:
        self.result = result or Success(SceneImagePromptText("A tavern at night, warm fire."))
        self.call = None

    def write(self, call):
        self.call = call
        return self.result


class FakeCompactor:
    def __init__(self, result=None) -> None:
        self.result = result or Success(SceneImagePromptText("tavern, fire, night"))
        self.call = None

    def compact(self, call):
        self.call = call
        return self.result


class FakeRenderer:
    def __init__(self, result=None) -> None:
        self.result = result or Success(RenderedImage(b"png-bytes", "image/png"))
        self.request = None
        self.calls = 0

    def render(self, request):
        self.calls += 1
        self.request = request
        return self.result


class FakeSettingReader:
    def __init__(self, setting=None) -> None:
        self.setting = setting
        self.broken = False

    def active(self):
        if self.broken:
            raise ImageSettingStoreError("down")
        if self.setting is None:
            return None
        return ImageGenerationSettingVersion(sid("setting-1"), self.setting, NOW, "admin", True)


class FakeCatalogReader:
    def __init__(self, models=(), loras=()) -> None:
        self.models = tuple(models)
        self.loras = tuple(loras)

    def list_models(self):
        return self.models

    def list_loras(self):
        return self.loras


DEFAULTS = SceneImageDefaults(
    turn_window=3,
    model="z-image-turbo",
    refine=False,
    refine_model="juggernaut-xl-ragnarok",
    refine_strength=0.35,
)


def request_operation(
    state=None,
    store=None,
    defaults=DEFAULTS,
    setting=None,
    catalog=None,
    by_revision=None,
    accounts=None,
    account_selection=None,
):
    game = FakeGameStore(
        state or w.game_state((w.TAVERN,), "eins", "zwei", "drei", "vier"), by_revision
    )
    images = store or FakeImageStore()
    ids = iter(sid(f"image-{n}") for n in range(1, 50))
    return (
        build_request_scene_image(
            LoadGame(game, game),
            images,
            ResolveImageGenerationPlan(
                FakeSettingReader(setting),
                catalog or FakeCatalogReader(),
                defaults,
                accounts or InMemoryImageAccountDirectory(PRIVATE, STUDIO),
                account_selection or InMemoryImageAccountSelectionStore(),
            ),
            defaults,
            new_id=lambda: next(ids),
            new_seed=lambda: 1234,
            now=lambda: NOW,
            active_window=timedelta(minutes=15),
        ),
        images,
    )


def test_requesting_an_image_writes_the_run_name_only_to_the_content_channel():
    from tests.application.diagnostics_double import FakeDiagnosticsLog

    diagnostics = FakeDiagnosticsLog()
    operation, _ = request_operation()
    operation._diagnostics = diagnostics

    accepted(operation)

    assert [(k, t["run_id"]) for k, _, t in diagnostics.contents] == [
        ("game_run.name", str(RUN_ID))
    ]
    assert diagnostics.contents[0][2]["name"]
    assert diagnostics.traced == [] and diagnostics.recorded == []


def request(initiator=INITIATOR, turn_sequence=None):
    return RequestSceneImageRequest(RUN_ID, initiator, turn_sequence)


def accepted(operation, **kwargs):
    result = operation.apply(request(**kwargs))
    assert isinstance(result, Success), result
    return result.data


def build_generate(catalog, store, resolver, writer, compactor, renderer, now):
    return GenerateSceneImage(
        ComposeImagePrompt(
            SceneImagePromptResolver(catalog),
            CompactImagePromptResolver(catalog),
            SceneImageGenreStyleResolver(catalog),
            resolver,
            WriteDetailedImagePrompt(writer),
            CompactImagePrompt(compactor, 5),
            5,
        ),
        RenderImage(renderer),
        store,
        now=lambda: now,
    )


def generate_operation(
    store, writer=None, compactor=None, renderer=None, resolver=None
) -> GenerateSceneImage:
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)
    return build_generate(
        catalog,
        store,
        resolver or FixedConfigurationResolver(),
        writer or FakePromptWriter(),
        compactor or FakeCompactor(),
        renderer or FakeRenderer(),
        NOW + timedelta(seconds=30),
    )


# --- RequestSceneImage -----------------------------------------------------


def test_a_request_stores_a_pending_image_for_the_latest_turn() -> None:
    operation, store = request_operation()

    requested = accepted(operation)

    assert requested.record.status is SceneImageStatus.PENDING
    assert requested.record.turn_sequence == 4
    assert requested.record.seed == 1234
    assert (requested.record.width, requested.record.height) == (1024, 1024)
    assert store.records[requested.record.image_id] == requested.record
    assert requested.job is not None and requested.job.record == requested.record


def test_the_job_carries_only_the_last_configured_turns() -> None:
    operation, _ = request_operation()

    job = accepted(operation).job

    assert [turn.narration for turn in job.turns] == ["zwei", "drei", "vier"]
    assert job.turns[0].player_input == "Eingabe 2"
    assert job.configuration == w.configuration()


def test_the_job_carries_the_cast_and_the_location_from_the_world_state() -> None:
    operation, _ = request_operation(w.game_state((w.TAVERN,), "eins", "Maren sieht Alma an."))

    world = accepted(operation).job.world

    assert world.location.label == "Wirtshaus"
    assert sorted(character.label for character in world.characters) == ["Alma", "Maren"]


def test_fewer_turns_than_the_window_use_what_exists() -> None:
    operation, _ = request_operation(w.game_state((w.TAVERN,), "eins"))

    assert len(accepted(operation).job.turns) == 1


def test_a_run_with_only_an_opening_uses_the_opening_at_sequence_zero() -> None:
    state = w.game_state((w.TAVERN,))
    state = replace(
        state,
        story=StoryState(
            initialization=StoryInitialization("Eine Taverne.", "Maren sitzt am Feuer.", NOW)
        ),
    )
    operation, _ = request_operation(state)

    requested = accepted(operation)

    assert requested.record.turn_sequence == 0
    assert requested.job.turns[0].narration == "Maren sitzt am Feuer."


def test_a_run_without_any_story_cannot_get_an_image() -> None:
    operation, store = request_operation(w.game_state((w.TAVERN,)))

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.NO_STORY
    assert store.records == {}


def test_a_past_turn_is_the_end_of_the_window_and_its_sequence_is_stored() -> None:
    operation, store = request_operation()

    requested = accepted(operation, turn_sequence=3)

    assert requested.record.turn_sequence == 3
    assert [turn.narration for turn in requested.job.turns] == ["eins", "zwei", "drei"]
    assert store.records[requested.record.image_id].turn_sequence == 3


def test_a_past_turn_near_the_start_uses_the_turns_that_exist() -> None:
    operation, _ = request_operation()

    job = accepted(operation, turn_sequence=1).job

    assert [turn.narration for turn in job.turns] == ["eins"]


def test_a_past_turn_takes_the_world_of_its_own_revision() -> None:
    state = w.game_state((w.TAVERN,), "eins", "Maren sieht Alma an.", "drei")
    earlier = w.game_state((w.TAVERN,), "eins", "Maren sieht Alma an.")
    # Turn 2 resulted in revision 3; only that snapshot has the tavern as scene.
    operation, _ = request_operation(state, by_revision={StateRevision(3): earlier})

    job = accepted(operation, turn_sequence=2).job

    assert job.world.location.label == "Wirtshaus"
    assert sorted(character.label for character in job.world.characters) == ["Alma", "Maren"]


def test_the_latest_turn_given_explicitly_is_the_same_as_none() -> None:
    operation, _ = request_operation()

    assert accepted(operation, turn_sequence=4).record.turn_sequence == 4


def test_the_opening_can_be_requested_while_turns_exist() -> None:
    state = replace(
        w.game_state((w.TAVERN,), "eins", "zwei"),
        story=replace(
            w.game_state((w.TAVERN,), "eins", "zwei").story,
            initialization=StoryInitialization("Eine Taverne.", "Maren sitzt am Feuer.", NOW),
        ),
    )
    operation, _ = request_operation(state)

    requested = accepted(operation, turn_sequence=0)

    assert requested.record.turn_sequence == 0
    assert requested.job.turns[0].narration == "Maren sitzt am Feuer."


def test_an_unknown_turn_sequence_is_not_found_and_stores_nothing() -> None:
    operation, store = request_operation()

    for sequence in (5, -1, 0):  # 0: no opening stored in this state
        result = operation.apply(request(turn_sequence=sequence))

        assert isinstance(result, Failure)
        assert result.error.kind is SceneImageErrorKind.NOT_FOUND
    assert store.records == {}


def test_without_a_setting_the_defaults_make_the_plan() -> None:
    operation, _ = request_operation(
        defaults=replace(DEFAULTS, refine=True, negative_prompt="bad", refine_negative_prompt="worse")
    )

    record = accepted(operation).record

    assert (record.model, record.refine, record.refine_model, record.refine_strength) == (
        "z-image-turbo",
        True,
        "juggernaut-xl-ragnarok",
        0.35,
    )
    assert record.prompt_style is PromptStyle.SENTENCES
    assert record.loras == ()
    assert (record.negative_prompt, record.refine_negative_prompt) == ("bad", "worse")


SDXL = ImageModelEntry(
    "sdxl.modal", "SDXL", "sdxl-adapter", PromptStyle.TAGS, lora_kind="sdxl", steps=30, guidance=5.0
)
FLAT = ImageModelEntry("flat.modal", "Flat", "flat-adapter", PromptStyle.SENTENCES, guidance=0.0)
UNKNOWN_GUIDANCE = ImageModelEntry("unk.modal", "Unk", "unk-adapter", PromptStyle.SENTENCES)
REFINER = ImageModelEntry(
    "refiner.modal", "Ref", "refiner-adapter", PromptStyle.TAGS, guidance=4.0, capabilities=("sdxl_refine",)
)
HAT = ImageLoraEntry("hat.safetensors", "Hat", "sdxl", 0.8, ("sdxl.modal",), trigger_words=("fancyhat",))
CAT = ImageLoraEntry("cat.safetensors", "Cat", "sdxl", 1.0, ("sdxl.modal",), trigger_words=("fancyhat", "cat"))
CATALOG = FakeCatalogReader((SDXL, FLAT, UNKNOWN_GUIDANCE, REFINER), (HAT, CAT))


def plan_for(setting, defaults=DEFAULTS):
    operation, _ = request_operation(setting=setting, catalog=CATALOG, defaults=defaults)
    return accepted(operation).record


def test_a_setting_makes_the_plan_with_loras_style_and_refine() -> None:
    setting = ImageGenerationSetting(
        "sdxl.modal",
        loras=(SelectedLora("cat.safetensors", 1.5), SelectedLora("hat.safetensors", 0.9)),
        refine_enabled=True,
        refine_model_key="refiner.modal",
        refine_strength=0.5,
        negative_prompt="blurry",
        refine_negative_prompt="ugly",
    )

    record = plan_for(setting)

    assert (record.model, record.prompt_style) == ("sdxl-adapter", PromptStyle.TAGS)
    assert [(l.file, l.weight, l.trigger_words) for l in record.loras] == [
        ("cat.safetensors", 1.5, ("fancyhat", "cat")),
        ("hat.safetensors", 0.9, ("fancyhat",)),
    ]
    assert (record.refine, record.refine_model, record.refine_strength) == (True, "refiner-adapter", 0.5)
    assert (record.negative_prompt, record.refine_negative_prompt) == ("blurry", "ugly")


def test_refine_is_off_unless_the_setting_enables_it() -> None:
    record = plan_for(ImageGenerationSetting("sdxl.modal", refine_model_key="refiner.modal"))

    assert (record.refine, record.refine_model) == (False, None)


def test_negative_prompts_are_planned_only_for_models_with_guidance_above_zero() -> None:
    flat = plan_for(ImageGenerationSetting("flat.modal", negative_prompt="blurry"))
    unknown = plan_for(ImageGenerationSetting("unk.modal", negative_prompt="blurry"))
    guided = plan_for(ImageGenerationSetting("sdxl.modal", negative_prompt="blurry"))
    flat_refined = plan_for(
        ImageGenerationSetting(
            "sdxl.modal", refine_enabled=True, refine_model_key="refiner.modal", refine_negative_prompt="ugly"
        )
    )

    assert flat.negative_prompt is None
    assert unknown.negative_prompt is None
    assert guided.negative_prompt == "blurry"
    assert flat_refined.refine_negative_prompt == "ugly"
    assert flat_refined.negative_prompt is None


def test_a_setting_that_no_longer_fits_the_catalog_is_a_configuration_failure() -> None:
    operation, store = request_operation(
        setting=ImageGenerationSetting("gone.modal"), catalog=CATALOG
    )

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.CONFIGURATION
    assert "passt nicht mehr zum Katalog" in result.error.message
    assert store.records == {}


def test_an_unreadable_setting_is_a_store_failure() -> None:
    operation, store = request_operation()
    operation._resolve_plan._settings.broken = True

    result = operation.apply(request())

    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE
    assert store.records == {}


def selected(account_id: str) -> InMemoryImageAccountSelectionStore:
    return InMemoryImageAccountSelectionStore(ImageAccountSelection(account_id, NOW, "admin"))


def test_the_plan_names_the_selected_account_with_and_without_a_setting() -> None:
    fallback, _ = request_operation(account_selection=selected("studio"))
    planned, _ = request_operation(
        setting=ImageGenerationSetting("sdxl.modal"),
        catalog=CATALOG,
        account_selection=selected("studio"),
    )

    assert accepted(fallback).record.account_id == "studio"
    assert accepted(planned).record.account_id == "studio"


def test_without_a_selected_account_the_first_one_is_planned() -> None:
    operation, _ = request_operation()

    assert accepted(operation).record.account_id == "privat"


def test_without_any_account_the_plan_names_none() -> None:
    operation, _ = request_operation(accounts=InMemoryImageAccountDirectory())

    assert accepted(operation).record.account_id is None


def test_a_selected_account_that_is_gone_is_refused_instead_of_using_another() -> None:
    operation, store = request_operation(account_selection=selected("weg"))

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.CONFIGURATION
    assert "nicht mehr eingerichtet" in result.error.message
    assert store.records == {}


def test_unreadable_accounts_are_refused_without_telling_the_player_the_reason() -> None:
    accounts = InMemoryImageAccountDirectory(PRIVATE)
    accounts.fail_with = ImageAccountDirectoryError("/app/configs/x.toml: accounts.privat.url")
    operation, store = request_operation(accounts=accounts)

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.CONFIGURATION
    assert "/app/configs" not in result.error.message
    assert store.records == {}


def test_an_unreadable_account_selection_is_a_store_failure() -> None:
    selection = InMemoryImageAccountSelectionStore()
    selection.fail_with = ImageAccountStoreError("down")
    operation, store = request_operation(account_selection=selection)

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE
    assert store.records == {}


def test_a_non_member_is_denied_before_anything_is_stored() -> None:
    operation, store = request_operation()

    result = operation.apply(request(initiator=OUTSIDER))

    assert isinstance(result, Failure)
    assert store.records == {}


def test_a_second_request_for_the_same_turn_reuses_the_running_image() -> None:
    operation, store = request_operation()
    first = accepted(operation)

    second = accepted(operation)

    assert second.record.image_id == first.record.image_id
    assert second.job is None
    assert len(store.records) == 1


def test_a_stale_pending_image_does_not_block_a_new_request() -> None:
    operation, store = request_operation()
    first = accepted(operation)
    store.records[first.record.image_id] = replace(
        first.record, created_at=NOW - timedelta(hours=2)
    )

    second = accepted(operation)

    assert second.record.image_id != first.record.image_id
    assert second.job is not None


def test_a_finished_image_does_not_block_a_new_request() -> None:
    operation, store = request_operation()
    first = accepted(operation)
    store.complete(first.record.image_id, SceneImageContent(b"x", "image/png"), NOW)

    assert accepted(operation).job is not None


def test_a_store_failure_becomes_a_typed_failure() -> None:
    store = FakeImageStore()
    store.unavailable = True
    operation, _ = request_operation(store=store)

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE


# --- GenerateSceneImage ----------------------------------------------------


def job_for(setting=None, catalog=None, **default_overrides):
    operation, store = request_operation(
        defaults=replace(DEFAULTS, **default_overrides), setting=setting, catalog=catalog
    )
    return accepted(operation).job, store


def test_a_job_writes_the_prompt_renders_and_stores_the_image() -> None:
    job, store = job_for()
    renderer = FakeRenderer()
    resolver = FixedConfigurationResolver()
    writer = FakePromptWriter()

    result = generate_operation(store, writer=writer, renderer=renderer, resolver=resolver).apply(
        job
    )

    assert isinstance(result, Success)
    image_id = job.record.image_id
    assert store.records[image_id].status is SceneImageStatus.READY
    assert store.contents[image_id] == SceneImageContent(b"png-bytes", "image/png")
    assert store.saved_prompts[image_id] == ("A tavern at night, warm fire.", None)
    assert resolver.tasks == [GenerationTask.SCENE_IMAGE]
    assert [turn.narration for turn in writer.call.request.turns] == ["zwei", "drei", "vier"]
    assert writer.call.request.language == "de"
    assert renderer.request.prompt == "A tavern at night, warm fire."
    assert (renderer.request.seed, renderer.request.width, renderer.request.height) == (
        1234,
        1024,
        1024,
    )
    assert renderer.request.model == "z-image-turbo"
    assert renderer.request.refinement is None


def test_the_prompt_writer_receives_the_world_context_of_the_job() -> None:
    operation, store = request_operation(w.game_state((w.TAVERN,), "eins", "Maren tritt ein."))
    job = accepted(operation).job
    writer = FakePromptWriter()

    generate_operation(store, writer=writer).apply(job)

    assert job.world.characters
    assert writer.call.request.world == job.world


def test_the_prompt_writer_receives_the_scene_image_instructions() -> None:
    job, store = job_for()
    writer = FakePromptWriter()

    generate_operation(store, writer=writer).apply(job)

    system_prompt = "\n".join(writer.call.request.system_prompts)
    assert "Bildgenerierungsmodell" in system_prompt


def test_refine_adds_a_compact_prompt_and_a_refinement_to_the_render() -> None:
    job, store = job_for(refine=True, refine_strength=0.5)
    compactor = FakeCompactor(
        Success(SceneImagePromptText("one two three four five six seven"))
    )
    renderer = FakeRenderer()

    result = generate_operation(store, compactor=compactor, renderer=renderer).apply(job)

    assert isinstance(result, Success)
    assert compactor.call.request.prompt == "A tavern at night, warm fire."
    assert compactor.call.request.max_words == 5
    assert store.saved_prompts[job.record.image_id][1] == "one two three four five"
    refinement = renderer.request.refinement
    assert (refinement.prompt, refinement.model, refinement.strength) == (
        "one two three four five",
        "juggernaut-xl-ragnarok",
        0.5,
    )


def test_no_compact_call_without_refine() -> None:
    job, store = job_for()
    compactor = FakeCompactor()

    generate_operation(store, compactor=compactor).apply(job)

    assert compactor.call is None


def test_a_prompt_failure_is_recorded_and_nothing_is_rendered() -> None:
    job, store = job_for()
    writer = FakePromptWriter(Failure(LLMError(LLMErrorKind.TIMEOUT, "zu langsam")))
    renderer = FakeRenderer()

    result = generate_operation(store, writer=writer, renderer=renderer).apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.PROMPT_FAILED
    record = store.records[job.record.image_id]
    assert record.status is SceneImageStatus.FAILED
    assert "zu langsam" in record.error_message
    assert renderer.calls == 0


def test_a_compact_prompt_failure_is_recorded_and_nothing_is_rendered() -> None:
    job, store = job_for(refine=True)
    compactor = FakeCompactor(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "offline")))
    renderer = FakeRenderer()

    result = generate_operation(store, compactor=compactor, renderer=renderer).apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.PROMPT_FAILED
    assert store.records[job.record.image_id].status is SceneImageStatus.FAILED
    assert renderer.calls == 0


def test_a_render_failure_keeps_the_prompt_and_records_the_failure() -> None:
    job, store = job_for()
    renderer = FakeRenderer(
        Failure(ImageGenError(ImageGenErrorKind.AUTHENTICATION, "Token abgelehnt"))
    )

    result = generate_operation(store, renderer=renderer).apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.RENDER_FAILED
    record = store.records[job.record.image_id]
    assert record.status is SceneImageStatus.FAILED
    assert record.prompt == "A tavern at night, warm fire."
    assert "Token abgelehnt" in record.error_message
    assert job.record.image_id not in store.contents


def test_a_missing_prompt_task_is_a_recorded_configuration_failure(tmp_path) -> None:
    job, store = job_for()
    catalog = FilePromptPackageCatalog(tmp_path)
    operation = build_generate(
        catalog,
        store,
        FixedConfigurationResolver(),
        FakePromptWriter(),
        FakeCompactor(),
        FakeRenderer(),
        NOW,
    )

    result = operation.apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.CONFIGURATION
    assert store.records[job.record.image_id].status is SceneImageStatus.FAILED


def test_a_store_failure_while_saving_the_prompt_stops_before_rendering() -> None:
    job, store = job_for()
    renderer = FakeRenderer()
    store.fail_on = "save_prompts"

    result = generate_operation(store, renderer=renderer).apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE
    assert renderer.calls == 0


def test_a_store_failure_while_completing_is_reported_without_a_failure_record() -> None:
    job, store = job_for()
    store.fail_on = "complete"

    result = generate_operation(store).apply(job)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE
    assert store.records[job.record.image_id].status is SceneImageStatus.PENDING


# --- leaves of the image generation ---------------------------------------


def test_the_write_leaf_returns_the_prompt_text_or_a_prompt_failure() -> None:
    job, _ = job_for()
    generation = FixedConfigurationResolver().resolve(GenerationTask.SCENE_IMAGE).data

    ok = WriteDetailedImagePrompt(FakePromptWriter()).apply(
        WriteDetailedImagePromptRequest(job, ("anweisung",), generation)
    )
    failed = WriteDetailedImagePrompt(
        FakePromptWriter(Failure(LLMError(LLMErrorKind.TIMEOUT, "zu langsam")))
    ).apply(WriteDetailedImagePromptRequest(job, ("anweisung",), generation))

    assert ok == Success("A tavern at night, warm fire.")
    assert failed.error.kind is SceneImageErrorKind.PROMPT_FAILED


def test_the_compact_leaf_cuts_the_text_to_the_maximum_words() -> None:
    generation = FixedConfigurationResolver().resolve(GenerationTask.SCENE_IMAGE).data
    compactor = FakeCompactor(Success(SceneImagePromptText("a b c d e f g")))

    result = CompactImagePrompt(compactor, 3).apply(
        CompactDetailedPromptRequest("langer prompt", ("kürzen",), generation)
    )

    assert result == Success("a b c")
    assert compactor.call.request.max_words == 3


def test_the_render_leaf_adds_a_refinement_only_with_a_compact_prompt() -> None:
    job, _ = job_for(refine=True)
    renderer = FakeRenderer()
    leaf = RenderImage(renderer)

    leaf.apply(RenderImageRequest(job.record, ComposedImagePrompts("haupt", None)))
    assert renderer.request.refinement is None
    leaf.apply(RenderImageRequest(job.record, ComposedImagePrompts("haupt", "kurz")))
    assert renderer.request.refinement.prompt == "kurz"


def test_the_render_leaf_uses_the_account_of_the_plan() -> None:
    job, _ = job_for()
    renderer = FakeRenderer()

    RenderImage(renderer).apply(
        RenderImageRequest(
            replace(job.record, account_id="studio"), ComposedImagePrompts("haupt", None)
        )
    )

    assert renderer.request.account_id == "studio"


# --- reads -----------------------------------------------------------------


def member_runs() -> FakeGameStore:
    """The run of the images, with ``INITIATOR`` as its only member."""
    return FakeGameStore(None)


def finished_image():
    job, store = job_for()
    generate_operation(store).apply(job)
    return job.record.image_id, store


def test_a_member_can_list_load_and_download_an_image() -> None:
    image_id, store = finished_image()

    listed = ListSceneImages(member_runs(), store).apply(ListSceneImagesRequest(RUN_ID, INITIATOR))
    loaded = LoadSceneImage(member_runs(), store).apply(LoadSceneImageRequest(RUN_ID, image_id, INITIATOR))
    content = LoadSceneImageContent(member_runs(), store).apply(
        LoadSceneImageContentRequest(RUN_ID, image_id, INITIATOR)
    )

    assert [record.image_id for record in listed.data] == [image_id]
    assert loaded.data.status is SceneImageStatus.READY
    assert content.data == SceneImageContent(b"png-bytes", "image/png")


def test_an_outsider_and_a_missing_image_look_the_same() -> None:
    image_id, store = finished_image()

    outsider = LoadSceneImage(member_runs(), store).apply(LoadSceneImageRequest(RUN_ID, image_id, OUTSIDER))
    missing = LoadSceneImage(member_runs(), store).apply(
        LoadSceneImageRequest(RUN_ID, sid("nope"), INITIATOR)
    )
    outsider_content = LoadSceneImageContent(member_runs(), store).apply(
        LoadSceneImageContentRequest(RUN_ID, image_id, OUTSIDER)
    )

    assert outsider == missing
    assert outsider.error.kind is SceneImageErrorKind.NOT_FOUND
    assert outsider_content.error.kind is SceneImageErrorKind.NOT_FOUND


def test_content_of_a_pending_image_is_not_found() -> None:
    operation, store = request_operation()
    record = accepted(operation).record

    result = LoadSceneImageContent(member_runs(), store).apply(
        LoadSceneImageContentRequest(RUN_ID, record.image_id, INITIATOR)
    )

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.NOT_FOUND


def test_capabilities_report_only_that_images_are_on_and_the_turn_window() -> None:
    result = ReadSceneImageCapabilities(DEFAULTS).apply(ReadSceneImageCapabilitiesRequest())

    assert isinstance(result, Success)
    assert (result.data.enabled, result.data.turn_window) == (True, 3)


# --- archive (trash) ---------------------------------------------------------


def archive_operation(store, now=NOW, window=timedelta(minutes=15)):
    return ArchiveSceneImage(member_runs(), store, store, now=lambda: now, active_window=window)


def archive_request(image_id, initiator=INITIATOR):
    return ArchiveSceneImageRequest(RUN_ID, image_id, initiator)


def test_a_member_archives_a_finished_image_and_it_disappears_from_reads() -> None:
    image_id, store = finished_image()

    result = archive_operation(store).apply(archive_request(image_id))

    assert isinstance(result, Success)
    assert result.data.image_id == image_id
    assert image_id in store.archived
    listed = ListSceneImages(member_runs(), store).apply(ListSceneImagesRequest(RUN_ID, INITIATOR))
    loaded = LoadSceneImage(member_runs(), store).apply(LoadSceneImageRequest(RUN_ID, image_id, INITIATOR))
    assert listed.data == ()
    assert loaded.error.kind is SceneImageErrorKind.NOT_FOUND


def test_a_failed_image_can_be_archived() -> None:
    job, store = job_for()
    generate_operation(store, renderer=FakeRenderer(Failure(ImageGenError(
        ImageGenErrorKind.UNAVAILABLE, "down"
    )))).apply(job)

    result = archive_operation(store).apply(archive_request(job.record.image_id))

    assert isinstance(result, Success)


def test_a_running_image_is_blocked_and_stays_active() -> None:
    operation, store = request_operation()
    record = accepted(operation).record

    result = archive_operation(store, now=record.created_at).apply(
        archive_request(record.image_id)
    )

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageErrorKind.IN_PROGRESS
    assert store.archived == set()


def test_an_abandoned_pending_image_can_be_archived() -> None:
    operation, store = request_operation()
    record = accepted(operation).record

    result = archive_operation(
        store, now=record.created_at + timedelta(minutes=16)
    ).apply(archive_request(record.image_id))

    assert isinstance(result, Success)


def test_an_outsider_and_a_missing_image_cannot_be_archived() -> None:
    image_id, store = finished_image()

    outsider = archive_operation(store).apply(archive_request(image_id, OUTSIDER))
    missing = archive_operation(store).apply(archive_request(sid("nope")))

    assert outsider == missing
    assert outsider.error.kind is SceneImageErrorKind.NOT_FOUND
    assert store.archived == set()


def test_archiving_twice_reports_not_found() -> None:
    image_id, store = finished_image()
    archive_operation(store).apply(archive_request(image_id))

    again = archive_operation(store).apply(archive_request(image_id))

    assert again.error.kind is SceneImageErrorKind.NOT_FOUND


def test_a_store_failure_while_archiving_becomes_a_typed_failure() -> None:
    image_id, store = finished_image()
    store.unavailable = True

    result = archive_operation(store).apply(archive_request(image_id))

    assert result.error.kind is SceneImageErrorKind.STORE_UNAVAILABLE


def test_chosen_trigger_words_limit_the_planned_words_and_none_chosen_plans_all() -> None:
    setting = ImageGenerationSetting(
        "sdxl.modal",
        loras=(SelectedLora("cat.safetensors", 1.0, ("cat",)), SelectedLora("hat.safetensors", 0.9)),
    )

    record = plan_for(setting)

    assert [(l.file, l.trigger_words) for l in record.loras] == [
        ("cat.safetensors", ("cat",)),
        ("hat.safetensors", ("fancyhat",)),
    ]


def test_an_outsider_and_an_unknown_run_list_no_images() -> None:
    image_id, store = finished_image()
    operation = ListSceneImages(member_runs(), store)

    outsider = operation.apply(ListSceneImagesRequest(RUN_ID, OUTSIDER))
    unknown = operation.apply(ListSceneImagesRequest(sid("elsewhere"), INITIATOR))

    assert outsider == unknown == Success(())


def test_an_unreadable_run_is_a_store_failure_of_every_image_operation() -> None:
    image_id, store = finished_image()

    class DownRuns:
        def load_run(self, run_id):
            raise GameStateStoreError("down")

    results = (
        ListSceneImages(DownRuns(), store).apply(
            ListSceneImagesRequest(RUN_ID, INITIATOR)
        ),
        LoadSceneImage(DownRuns(), store).apply(
            LoadSceneImageRequest(RUN_ID, image_id, INITIATOR)
        ),
        LoadSceneImageContent(DownRuns(), store).apply(
            LoadSceneImageContentRequest(RUN_ID, image_id, INITIATOR)
        ),
        ArchiveSceneImage(
            DownRuns(), store, store, now=lambda: NOW, active_window=timedelta(minutes=15)
        ).apply(archive_request(image_id)),
    )

    assert [result.error.kind for result in results] == [
        SceneImageErrorKind.STORE_UNAVAILABLE
    ] * 4
    assert image_id not in store.archived
