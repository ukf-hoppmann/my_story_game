from __future__ import annotations

import re
import time
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from story_game.api import create_app
from story_game.api.config import ApiSettings
from story_game.api.background_turns import BackgroundTurnRunner
from story_game.api.dependencies import (
    ApiDependencies,
    TurnOperations,
    get_current_initiator,
)
from story_game.api.mappers import game_from_api
from story_game.api.schemas.state import GameDocument
from story_game.application import (
    ConfirmGameRunProposal,
    GenerateStory,
    PlayStoryTurn,
    ProposeGameRun,
    RunInitiator,
    StartPlaythrough,
    SummarizeStory,
    Failure,
    Success,
)
from story_game.application.diagnostics import NullDiagnosticsLog
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.interrupt_pending_turns import InterruptPendingTurns
from story_game.application.load_continuation_options import LoadContinuationOptions
from story_game.application.load_player_input import LoadOpenPlayerInput, LoadPlayerInput
from story_game.application.submit_story_turn import SubmitStoryTurn
from story_game.application.diagnostics_reporting import ReportFrontendError
from story_game.application.game_models import RunSummary
from story_game.application.game_state import (
    CommitCompletedTurn,
    CreateGameRun,
    GameStateOperations,
    ListPlayableRuns,
    LoadGame,
    PromptProfileValidator,
    EditRunCharacter,
    UpdateGameConfiguration,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateProfile,
    ExtractionPromptSelectionResolver,
    LLMError,
    LLMErrorKind,
    StoryInitializationPromptResolver,
    StoryPromptSelectionResolver,
    SummaryPromptSelectionResolver,
    TurnChangeCandidate,
    InitialStoryText,
)
from story_game.application.player_input import NewPlayerInput, PlayerInputStatus
from story_game.application.ports import (
    GameStateConflictError,
    GameStateNotFoundError,
    GameStateTurnInProgressError,
)
from story_game.application.replay_story_input import ReplayStoryInput
from story_game.application.rewind_story_to_input import RewindStoryToInput
from story_game.application.story_initialization import GenerateInitialStoryState
from story_game.application.story_turn_context import build_story_turn_context_selection
from story_game.domain import (
    EntityKind,
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    GameState,
    Gender,
    StableId,
    StateRevision,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.persistence.in_memory_proposal_store import (
    InMemoryProposalStore,
)
from tests.application.authentication_double import build_authentication
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.story_summary_double import fixed_interval_policy
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.application.world_tracking_double import FixedWorldTrackingPolicy
from tests.ids import sid, uuid_text

from tests.api.llm_doubles import (
    FakeGenerationConfigurationResolver,
    FakeMainQuestCheckPort,
    FakeWorldTidyPort,
    FakeMainQuestDerivationPort,
    FakeStoryGenerationPort,
    FakeStoryInitializationPort,
    FakeStorySummaryPort,
    FakeTurnExtractionPort,
    UnreachableStoryInitializationPort,
)
from story_game.application.extract_story_turn_changes import build_extract_story_turn_changes
from story_game.application.initialize_story import build_initialize_story
from story_game.application.llm import MainQuestPromptResolver
from story_game.application.main_quest.abandon_goal import AbandonGoal
from story_game.application.main_quest.change_goal_stages import ChangeGoalStages
from story_game.application.main_quest.remove_goal_entry import RemoveGoalEntry
from story_game.application.main_quest.check_main_quest import CheckMainQuest
from story_game.application.main_quest.recheck_main_quest import RecheckMainQuest
from story_game.application.world_approval.approve_goals import ApproveGoals
from story_game.application.llm import WorldTidyPromptResolver
from story_game.application.world_tidying.tidy_world import build_tidy_world
from story_game.application.main_quest.follow_main_quest import build_follow_main_quest
from story_game.application.main_quest.operations import GoalOperations
from story_game.application.main_quest.derive_main_quest import DeriveMainQuest
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.application.main_quest.propose_main_quest import ProposeMainQuest
from story_game.application.main_quest.start_main_quest import StartMainQuest
from story_game.application.select_always_included import SelectAlwaysIncluded
from story_game.application.main_quest.reopen_goal import ReopenGoal
from tests.helpers.opening_candidate import opening_candidate
from story_game.application.world_approval.approve_initial_world import build_approve_initial_world
from story_game.application.world_approval.approve_story_turn_changes import build_approve_story_turn_changes
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
)

PROMPT_ROOT = Path(__file__).resolve().parents[2] / "prompts"
DEV_ISSUER = ApiSettings().dev_issuer
DEV_SUBJECT = ApiSettings().dev_subject


class MemoryGameStore:
    """Holds any number of runs/states in process memory, never on disk."""

    def __init__(self) -> None:
        self.runs: dict[StableId, GameRun] = {}
        self.states: dict[StableId, dict[StateRevision, GameState]] = {}
        self.inputs = InMemoryPlayerInputStore()
        self.options: dict[StableId, tuple[str, ...]] = {}

    def create(
        self,
        run: GameRun,
        state: GameState,
        continuation_options: tuple[str, ...] = (),
    ) -> None:
        if run.id in self.runs:
            raise GameStateConflictError("exists")
        self.runs[run.id] = run
        self.states[run.id] = {state.revision: state}
        self.options[run.id] = continuation_options

    def load_continuation_options(self, run_id: StableId) -> tuple[str, ...]:
        self.load_run(run_id)
        return self.options.get(run_id, ())

    def load_run(self, run_id: StableId) -> GameRun:
        try:
            return self.runs[run_id]
        except KeyError as error:
            raise GameStateNotFoundError("missing") from error

    def load_state(
        self, run_id: StableId, *, revision: StateRevision | None = None
    ) -> GameState:
        run = self.load_run(run_id)
        selected = revision or run.current_revision
        try:
            return self.states[run_id][selected]
        except KeyError as error:
            raise GameStateNotFoundError("missing revision") from error

    def update_configuration(self, request) -> GameState:
        run = self.runs[request.run_id]
        current = self.states[request.run_id][run.current_revision]
        updated = current.reconfigure(request.configuration, base_revision=request.base_revision)
        self.states[request.run_id][updated.revision] = updated
        self.runs[request.run_id] = replace(run, current_revision=updated.revision)
        return updated

    def commit_changes(self, request) -> GameState:
        run = self.runs[request.run_id]
        self._require_no_pending_input(run.id)
        updated = self.states[run.id][run.current_revision].apply(request.changes)
        self.states[run.id][updated.revision] = updated
        self.runs[run.id] = replace(run, current_revision=updated.revision)
        return updated

    def _require_no_pending_input(self, run_id: StableId) -> None:
        if any(
            item.run_id == run_id and item.status is PlayerInputStatus.PENDING
            for item in self.inputs.inputs.values()
        ):
            raise GameStateTurnInProgressError("läuft")

    def commit_turn(self, request) -> GameState:
        self.inputs.complete(request)
        run = self.runs[request.run_id]
        current = self.states[request.run_id][run.current_revision]
        updated = current.complete_turn(
            request.changes, request.turn, request.new_summary_segment
        )
        self.states[request.run_id][updated.revision] = updated
        self.runs[request.run_id] = replace(
            run, current_revision=updated.revision, updated_at=request.turn.completed_at
        )
        self.options[request.run_id] = request.continuation_options
        return updated

    def rewind(self, request) -> GameState:
        run = self.load_run(request.run_id)
        if run.current_revision != request.base_revision:
            raise GameStateConflictError("Revision")
        self._require_no_pending_input(run.id)
        current = self.states[run.id][run.current_revision]
        target_turn = next(
            (turn for turn in current.story.turns if turn.input_id == request.input_id),
            None,
        )
        if target_turn is None:
            raise GameStateNotFoundError("keine beantwortete Eingabe")
        sequence = target_turn.sequence.value
        later = {t.id for t in current.story.turns if t.sequence.value >= sequence}
        rewound = current.rewound_to(self.states[run.id][target_turn.based_on_revision])
        self.states[run.id][rewound.revision] = rewound
        self.runs[run.id] = replace(run, current_revision=rewound.revision)
        self.options[run.id] = ()
        for item in list(self.inputs.inputs.values()):
            if item.run_id == run.id and (
                item.status is PlayerInputStatus.FAILED or item.turn_id in later
            ):
                self.inputs.inputs[item.input_id] = replace(
                    item, status=PlayerInputStatus.ARCHIVED, failure=None
                )
        if request.reopen_input:
            archived = self.inputs.inputs[request.input_id]
            self.inputs.inputs[request.input_id] = replace(
                archived, status=PlayerInputStatus.PENDING, turn_id=None
            )
        elif request.replacement is not None:
            self.inputs.create_pending(request.replacement)
        return rewound

    def list_for_member(self, issuer: str, subject: str) -> tuple[RunSummary, ...]:
        return tuple(
            RunSummary(
                run_id=run.id,
                name=run.name,
                status=run.status,
                current_revision=run.current_revision,
                game_role=member.game_role,
                updated_at=run.updated_at,
            )
            for run in self.runs.values()
            for member in run.members
            if member.issuer == issuer and member.subject == subject
        )


def build_dependencies(
    store: MemoryGameStore,
    *,
    extraction_port=None,
    story_init_port=None,
    story_port=None,
    turn_extraction_port=None,
    main_quest_check_port=None,
    main_quest_derivation_port=None,
    world_tidy_port=None,
) -> ApiDependencies:
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)
    validator = PromptProfileValidator(catalog)
    generation_config = FakeGenerationConfigurationResolver()
    proposal_store = InMemoryProposalStore()

    operations = GameStateOperations(
        create=CreateGameRun(store, validator),
        load=LoadGame(store, store),
        update_configuration=UpdateGameConfiguration(store, store, validator),
        edit_character=EditRunCharacter(store, store),
        commit_turn=CommitCompletedTurn(store, store),
        list_playable_runs=ListPlayableRuns(store),
    )
    propose_run = ProposeGameRun(
        build_initialize_story(
            GenerateInitialStoryState(
                StoryInitializationPromptResolver(catalog),
                generation_config,
                story_init_port or FakeStoryInitializationPort(),
                lambda: datetime.now(UTC),
            ),
            build_extract_story_turn_changes(
                ExtractionPromptSelectionResolver(catalog),
                generation_config,
                extraction_port or FakeTurnExtractionPort(),
            ),
            DraftMainQuest(
                DeriveMainQuest(
                    MainQuestPromptResolver(catalog),
                    generation_config,
                    main_quest_derivation_port or FakeMainQuestDerivationPort(),
                )
            ),
            turn_schedule=FixedTurnSchedulePolicy(),
            approve_world=build_approve_initial_world(),
        ),
        proposal_store,
    )
    confirm_proposal = ConfirmGameRunProposal(
        proposal_store, CreateGameRun(store, validator), DeriveFactVisibility()
    )
    play_turn = PlayStoryTurn(
        LoadGame(store, store),
        build_story_turn_context_selection(),
        GenerateStory(
            StoryPromptSelectionResolver(catalog),
            generation_config,
            story_port or FakeStoryGenerationPort(),
        ),
        build_extract_story_turn_changes(
            ExtractionPromptSelectionResolver(catalog),
            generation_config,
            turn_extraction_port or FakeTurnExtractionPort(),
        ),
        build_approve_story_turn_changes(),
        SummarizeStory(
            SummaryPromptSelectionResolver(catalog),
            generation_config,
            FakeStorySummaryPort(),
        ),
        CommitCompletedTurn(store, store),
        follow_main_quest=build_follow_main_quest(
            MainQuestPromptResolver(catalog),
            generation_config,
            main_quest_check_port or FakeMainQuestCheckPort(),
        ),
        tidy_world=build_tidy_world(
            WorldTidyPromptResolver(catalog),
            generation_config,
            world_tidy_port or FakeWorldTidyPort(),
        ),
        inputs=store.inputs,
        summary_policy=fixed_interval_policy(4),
        world_tracking=FixedWorldTrackingPolicy(True),
        turn_schedule=FixedTurnSchedulePolicy(),
    )
    start_playthrough = StartPlaythrough(
        LoadGame(store, store), CreateGameRun(store, validator), store
    )
    turns = TurnOperations(
        submit=SubmitStoryTurn(store, store.inputs),
        replay=ReplayStoryInput(
            store, store.inputs, RewindStoryToInput(store, store.inputs, store)
        ),
        runner=BackgroundTurnRunner(ExecuteStoryTurn(play_turn, store.inputs)),
        load_input=LoadPlayerInput(store, store.inputs),
        load_open_input=LoadOpenPlayerInput(store, store.inputs),
        load_continuation_options=LoadContinuationOptions(store, store),
        interrupt_pending=InterruptPendingTurns(store.inputs),
    )
    return ApiDependencies(
        operations,
        propose_run,
        confirm_proposal,
        turns,
        start_playthrough,
        prompt_catalog=catalog,
        prompt_profile_validator=validator,
        report_frontend_error=ReportFrontendError(NullDiagnosticsLog()),
        goals=GoalOperations(
            abandon=AbandonGoal(store, store, store),
            reopen=ReopenGoal(store, store, store),
            change_stages=ChangeGoalStages(store, store, store),
            remove_entry=RemoveGoalEntry(store, store, store),
            recheck=RecheckMainQuest(
                store,
                store,
                store,
                store.inputs,
                FixedWorldTrackingPolicy(True),
                CheckMainQuest(
                    MainQuestPromptResolver(catalog),
                    generation_config,
                    main_quest_check_port or FakeMainQuestCheckPort(),
                ),
                ApproveGoals(),
            ),
            propose=ProposeMainQuest(
                store,
                store,
                store.inputs,
                FixedWorldTrackingPolicy(True),
                SelectAlwaysIncluded(),
                DraftMainQuest(
                    DeriveMainQuest(
                        MainQuestPromptResolver(catalog),
                        generation_config,
                        main_quest_derivation_port or FakeMainQuestDerivationPort(),
                    )
                ),
            ),
            start=StartMainQuest(store, store, store),
        ),
        authentication=build_authentication(),
    )


@pytest.fixture
def store() -> MemoryGameStore:
    return MemoryGameStore()


def dev_identity_app(
    dependencies: ApiDependencies, settings: ApiSettings | None = None
) -> object:
    """A FastAPI app that bypasses login and session.

    They have their own tests: ``tests/api/test_authentication.py`` and
    ``tests/infrastructure/auth/test_oidc_provider.py``.
    """
    app = create_app(dependencies, settings=settings or ApiSettings())
    app.dependency_overrides[get_current_initiator] = lambda: RunInitiator(
        DEV_ISSUER, DEV_SUBJECT
    )
    return app


@pytest.fixture
def client(store: MemoryGameStore) -> Iterator[TestClient]:
    with TestClient(dev_identity_app(build_dependencies(store))) as test_client:
        yield test_client


def start_draft_run(
    client: TestClient,
    *,
    run_name: str = "Der Leuchtturm von Talmoor",
    initial_prompt: str = "Ein Licht brennt, wo keines brennen sollte.",
    control_mode: str = "director",
    controllable_characters: list[dict] | None = None,
    character_decisions: list[dict] | None = None,
    item_decisions: list[dict] | None = None,
) -> dict:
    """Propose then immediately confirm — the two-step equivalent of what
    used to be one ``POST /api/v1/runs`` call, for tests that only care
    about the resulting DRAFT and are not exercising the proposal step
    itself."""
    proposal = client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": initial_prompt,
            "control_mode": control_mode,
            "controllable_characters": controllable_characters or [],
        },
    ).json()
    confirmed = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "run_name": run_name,
            "character_decisions": character_decisions or [],
            "item_decisions": item_decisions or [],
        },
    )
    return confirmed.json()


def complete_state_document() -> dict[str, object]:
    timestamp = "2026-08-06T00:00:00Z"
    return {
        "schema_version": 1,
        "game_run": {
            "id": uuid_text("run-1"),
            "name": "Almas und das magische Schwert",
            "status": "draft",
            "current_revision": 1,
            "members": [
                {
                    "issuer": DEV_ISSUER,
                    "subject": DEV_SUBJECT,
                    "game_role": "owner",
                    "controlled_entity_ids": [uuid_text("almas")],
                }
            ],
            "created_at": timestamp,
            "updated_at": timestamp,
        },
        "game_state": {
            "run_id": uuid_text("run-1"),
            "revision": 1,
            "configuration": {
                "language": "de",
                "prompt_profile": {
                    "genre": "dark_fantasy",
                    "tone": "balanced",
                    "prose_style": "balanced",
                    "perspective": "third_person_limited",
                    "pacing": "balanced",
                    "length": "standard",
                    "control_mode": "player",
                    "player_agency": "strict",
                    "consequence": "balanced",
                    "challenge": "balanced",
                    "content_profile": "teen",
                },
                "narrative_boundaries": ["Keine sexualisierte Gewalt"],
                "prompt_package_id": "story.base",
                "prompt_package_version": "1",
                "quests_enabled": False,
            },
            "world": {
                "entities": [
                    {
                        "id": uuid_text("almas"),
                        "kind": "character",
                        "label": "Almas",
                        "description": "",
                        "actor": {"role": "player"},
                        "conditions": [],
                        "aliases": [],
                        "inactive_at": None,
                        "profile": {
                            "age": "Mitte 30",
                            "gender": "",
                            "appearance": "",
                            "background": "",
                            "traits": "",
                            "abilities": "",
                            "edited_by_user": False,
                            "name_settled": False,
                        },
                    },
                    {
                        "id": uuid_text("dungeon"),
                        "kind": "location",
                        "label": "Dungeonkammer",
                        "description": "",
                        "actor": None,
                        "conditions": [],
                        "aliases": [],
                        "inactive_at": None,
                        "profile": None,
                    },
                ],
                "links": [],
                "facts": [
                    {
                        "id": uuid_text("dungeon-open"),
                        "statement": "Der Dungeon ist geöffnet.",
                        "visibility": {"scope": "public", "actor_id": None},
                        "subject_id": None,
                        "inactive_at": None,
                        "lifetime": "permanent",
                    }
                ],
                "knowledge": [],
                "rules": [
                    {
                        "id": uuid_text("silver-hurts-spirits"),
                        "statement": "Silber verletzt Geister.",
                        "visibility": {"scope": "public", "actor_id": None},
                    }
                ],
                "goals": [
                    {
                        "id": uuid_text("find-sword"),
                        "kind": "main",
                        "title": "Finde das magische Schwert",
                        "description": "Almas muss das Schwert finden.",
                        "status": "open",
                        "owner_entity_ids": [uuid_text("almas")],
                        "started_at": None,
                        "ended_at": None,
                        "stages": [
                            {
                                "text": "Spuren finden",
                                "target": 2,
                                "entries": [{"name": "Alte Karte", "counted_at": 1}],
                            }
                        ],
                    },
                    {
                        "id": uuid_text("old-errand"),
                        "kind": "side",
                        "title": "Den Brief überbringen",
                        "description": "Der Brief soll zum Turm.",
                        "status": "abandoned",
                        "owner_entity_ids": [],
                        "started_at": 1,
                        "ended_at": 2,
                        "stages": [
                            {"text": "Den Brief überbringen", "target": 1, "entries": []}
                        ],
                    },
                ],
                "scene_location_ids": [uuid_text("dungeon")],
            },
            "story": {
                "turns": [],
                "summaries": [],
                "current_turn_sequence": 0,
                "initialization": None,
            },
        },
    }


def seed_document(store: MemoryGameStore, document: dict[str, object]) -> None:
    loaded = game_from_api(GameDocument.model_validate(document))
    store.create(loaded.run, loaded.state)


def test_api_loads_a_seeded_complete_state_document(
    client: TestClient, store: MemoryGameStore
) -> None:
    document = complete_state_document()
    seed_document(store, document)

    loaded = client.get(f"/api/v1/runs/{uuid_text('run-1')}")

    assert loaded.status_code == 200
    assert loaded.json() == {**document, "open_input": None, "continuation_options": []}


def test_api_rejects_a_non_uuid_run_path(client: TestClient) -> None:
    response = client.get("/api/v1/runs/run-1")

    assert response.status_code == 422


def test_health_endpoint_is_independent_of_persistence(client: TestClient) -> None:
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["version"] == client.app.version


def test_the_version_is_the_installed_package_version(monkeypatch) -> None:
    from story_game.api import config

    monkeypatch.setattr(config, "_package_version", lambda name: "9.8.7")
    assert config.installed_version() == "9.8.7"

    def missing(name: str) -> str:
        raise config.PackageNotFoundError(name)

    monkeypatch.setattr(config, "_package_version", missing)
    assert config.installed_version() == "unbekannt"


def test_the_api_version_defaults_to_the_installed_version(monkeypatch) -> None:
    from story_game.api import config

    monkeypatch.delenv("STORY_GAME_API_VERSION", raising=False)
    assert ApiSettings.from_environment().version == config.installed_version()


def test_api_proposes_without_persisting_anything() -> None:
    store = MemoryGameStore()
    with TestClient(dev_identity_app(build_dependencies(store))) as client:
        response = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
                "control_mode": "director",
            },
        )

        assert response.status_code == 201
        body = response.json()
        assert "proposal_id" in body
        assert body["continuation"]["narration"]
        assert body["continuation"]["options"]
        assert body["suggested_title"]
        assert store.runs == {}


def test_api_starts_a_new_draft_run(client: TestClient) -> None:
    body = start_draft_run(client)

    assert body["game_run"]["status"] == "draft"
    assert body["game_state"]["revision"] == 1


def test_api_confirming_without_a_run_name_uses_the_suggested_title(
    store: MemoryGameStore,
) -> None:
    class TitledOpeningPort:
        def generate(self, call):
            return Success(
                InitialStoryText(
                    "[Test] Eröffnungsprosa.", (), suggested_title="Der Turm von Talmoor"
                )
            )

    with TestClient(
        dev_identity_app(build_dependencies(store, story_init_port=TitledOpeningPort()))
    ) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
                "control_mode": "director",
            },
        ).json()
        assert proposal["suggested_title"] == "Der Turm von Talmoor"

        confirmed = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "character_decisions": [],
                "item_decisions": [],
            },
        )

        assert confirmed.status_code == 201
        assert confirmed.json()["game_run"]["name"] == "Der Turm von Talmoor"


def test_api_confirming_lets_the_caller_assign_and_reject_proposed_characters(
    store: MemoryGameStore,
) -> None:
    class TwoCharacterExtractionPort:
        def extract(self, call):
            return Success(
                opening_candidate(
                    entities=(
                        CandidateEntity("maren", EntityKind.CHARACTER, "Maren"),
                        CandidateEntity("jonas", EntityKind.CHARACTER, "Jonas"),
                    )
                )
            )

    with TestClient(
        dev_identity_app(
            build_dependencies(store, extraction_port=TwoCharacterExtractionPort())
        )
    ) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Maren und Jonas erreichen den Turm.",
                "control_mode": "director",
                "controllable_characters": [{"name": "Maren"}],
            },
        ).json()

        assert len(proposal["suggested_player_entity_ids"]) == 1
        maren_id, jonas_id = (
            entity["id"] for entity in proposal["world"]["entities"]
        )
        assert proposal["suggested_player_entity_ids"] == [maren_id]

        confirmed = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "run_name": "Der Leuchtturm von Talmoor",
                "character_decisions": [
                    {"entity_id": maren_id, "role": "player", "removed": False},
                    {"entity_id": jonas_id, "role": "npc", "removed": True},
                ],
            },
        )

        assert confirmed.status_code == 201
        body = confirmed.json()
        member = body["game_run"]["members"][0]
        assert member["controlled_entity_ids"] == [maren_id]
        world_entity_ids = {
            entity["id"] for entity in body["game_state"]["world"]["entities"]
        }
        assert world_entity_ids == {maren_id}


def test_api_takes_a_profile_from_the_seed_and_from_the_confirmation(
    store: MemoryGameStore,
) -> None:
    class BrinaExtractionPort:
        def extract(self, call):
            return Success(
                opening_candidate(
                    entities=(
                        CandidateEntity(
                            "a",
                            EntityKind.CHARACTER,
                            "Brina",
                            profile=CandidateProfile(age="20", gender=Gender.FEMALE),
                        ),
                        CandidateEntity("b", EntityKind.CHARACTER, "Odo"),
                    )
                )
            )

    def profile(name_settled: bool = False, **texts: str) -> dict[str, object]:
        fields = ("age", "gender", "appearance", "background", "traits", "abilities")
        return {name: texts.get(name, "") for name in fields} | {
            "edited_by_user": False,
            "name_settled": name_settled,
        }

    with TestClient(
        dev_identity_app(build_dependencies(store, extraction_port=BrinaExtractionPort()))
    ) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Brina und Odo erreichen den Turm.",
                "control_mode": "player",
                "controllable_characters": [
                    {"name": "Brina", "profile": {"age": "Mitte 30"}}
                ],
            },
        ).json()
        brina, odo = proposal["world"]["entities"]
        assert brina["profile"] == profile(True, age="Mitte 30", gender="female")

        confirmed = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "character_decisions": [
                    {"entity_id": brina["id"], "role": "player"},
                    {
                        "entity_id": odo["id"],
                        "role": "npc",
                        "description": "Hütet den Turm.",
                        "profile": {"traits": "wortkarg"},
                    },
                ],
            },
        )

    assert confirmed.status_code == 201
    first, second = confirmed.json()["game_state"]["world"]["entities"]
    assert first["profile"] == profile(True, age="Mitte 30", gender="female")
    assert (second["description"], second["profile"]) == (
        "Hütet den Turm.",
        profile(traits="wortkarg"),
    )


def test_api_lists_runs_for_the_dev_identity(client: TestClient) -> None:
    created = start_draft_run(client)

    listed = client.get("/api/v1/runs")

    assert listed.status_code == 200
    run_ids = [entry["id"] for entry in listed.json()["runs"]]
    assert created["game_run"]["id"] in run_ids


def test_api_starts_a_playthrough_from_a_draft(client: TestClient) -> None:
    draft = start_draft_run(client)

    playthrough = client.post(
        f"/api/v1/runs/{draft['game_run']['id']}/playthroughs"
    )

    assert playthrough.status_code == 201
    body = playthrough.json()
    assert body["game_run"]["status"] == "active"
    assert body["game_run"]["id"] != draft["game_run"]["id"]
    assert body["game_state"]["world"] == draft["game_state"]["world"]


def test_api_persists_the_opening_narration_through_confirm_reload_and_fork(
    client: TestClient,
) -> None:
    proposal = client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
            "control_mode": "director",
            "controllable_characters": [],
        },
    ).json()

    draft = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "run_name": "Der Leuchtturm von Talmoor",
            "character_decisions": [],
            "item_decisions": [],
        },
    ).json()

    expected = {
        "prompt": "Ein Licht brennt, wo keines brennen sollte.",
        "narration": proposal["continuation"]["narration"],
        "completed_at": draft["game_state"]["story"]["initialization"]["completed_at"],
    }
    assert draft["game_state"]["story"]["initialization"] == expected

    reloaded = client.get(f"/api/v1/runs/{draft['game_run']['id']}")
    assert reloaded.json()["game_state"]["story"]["initialization"] == expected

    active = client.post(
        f"/api/v1/runs/{draft['game_run']['id']}/playthroughs"
    ).json()
    assert active["game_state"]["story"]["initialization"] == expected


def test_api_keeps_the_opening_options_through_confirm_playthrough_and_reload(
    client: TestClient,
) -> None:
    proposal = client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
            "control_mode": "director",
            "controllable_characters": [],
        },
    ).json()
    options = proposal["continuation"]["options"]
    assert options

    draft = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "run_name": "Der Leuchtturm von Talmoor",
            "character_decisions": [],
            "item_decisions": [],
        },
    ).json()
    active = client.post(f"/api/v1/runs/{draft['game_run']['id']}/playthroughs").json()

    assert client.get(f"/api/v1/runs/{draft['game_run']['id']}").json()[
        "continuation_options"
    ] == options
    assert client.get(f"/api/v1/runs/{active['game_run']['id']}").json()[
        "continuation_options"
    ] == options


def test_api_replaces_the_options_after_a_turn_and_a_replay(
    client: TestClient,
) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id, "Ich öffne die Tür.")
    turn_options = first["result"]["continuation"]["options"]
    assert turn_options
    assert client.get(f"/api/v1/runs/{run_id}").json()["continuation_options"] == turn_options

    replay(client, run_id, first["input_id"])
    wait_for_input(client, run_id, first["input_id"])

    reloaded = client.get(f"/api/v1/runs/{run_id}").json()
    # The re-run turn stored its own, fresh set.
    assert reloaded["continuation_options"] == turn_options


def test_api_rejects_a_playthrough_from_a_non_draft_source(client: TestClient) -> None:
    draft = start_draft_run(client)
    active = client.post(
        f"/api/v1/runs/{draft['game_run']['id']}/playthroughs"
    ).json()

    response = client.post(f"/api/v1/runs/{active['game_run']['id']}/playthroughs")

    assert response.status_code == 409
    assert response.json()["error"] == "playthrough_source_not_draft"


def active_run_id(client: TestClient) -> str:
    draft = start_draft_run(client)
    return client.post(f"/api/v1/runs/{draft['game_run']['id']}/playthroughs").json()[
        "game_run"
    ]["id"]


def wait_for_input(client: TestClient, run_id: str, input_id: str) -> dict:
    """Poll the input like the frontend does, until it left ``pending``."""
    for _ in range(200):
        body = client.get(f"/api/v1/runs/{run_id}/inputs/{input_id}").json()
        if body["status"] != "pending":
            return body
        time.sleep(0.02)
    raise AssertionError("Der Zug ist nicht fertig geworden")


def play_turn_and_wait(client: TestClient, run_id: str, text: str = "Ich öffne die Tür.") -> dict:
    accepted = client.post(f"/api/v1/runs/{run_id}/turns", json={"player_input": text})
    assert accepted.status_code == 202, accepted.text
    return wait_for_input(client, run_id, accepted.json()["input_id"])


def test_api_accepts_a_turn_with_202_and_the_input_id(client: TestClient) -> None:
    run_id = active_run_id(client)

    response = client.post(
        f"/api/v1/runs/{run_id}/turns", json={"player_input": "Ich öffne die Tür."}
    )

    assert response.status_code == 202
    body = response.json()
    assert set(body) == {"input_id", "status"}
    assert body["status"] == "pending"
    UUID(body["input_id"])


def test_api_reports_the_finished_turn_through_the_input(client: TestClient) -> None:
    run_id = active_run_id(client)

    body = play_turn_and_wait(client, run_id, "  Ich öffne die Tür.  ")

    assert body["status"] == "done"
    assert body["text"] == "Ich öffne die Tür."
    assert body["error"] is None
    result = body["result"]
    assert result["state"]["revision"] == 2
    assert result["summary_failed"] is False
    assert result["continuation"]["narration"] == result["state"]["story"]["turns"][-1]["narration"]
    assert result["continuation"]["options"]
    turn = result["state"]["story"]["turns"][-1]
    assert turn["input_id"] == body["input_id"]


def test_api_rejects_a_second_turn_while_one_is_pending(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    run = store.load_run(StableId(UUID(run_id)))
    store.inputs.create_pending(
        NewPlayerInput(StableId.new(), run.id, DEV_ISSUER, DEV_SUBJECT, "Läuft noch.")
    )

    response = client.post(
        f"/api/v1/runs/{run_id}/turns", json={"player_input": "Noch einer."}
    )

    assert response.status_code == 409
    assert response.json()["error"] == "turn_in_progress"
    assert len(store.inputs.inputs) == 1


def test_api_shows_a_failed_turn_with_kind_message_and_timeout(store) -> None:
    dependencies = build_dependencies(store, story_port=FakeStoryGenerationPort(
        Failure(LLMError(LLMErrorKind.TIMEOUT, "Zeitlimit erreicht.", True, 600.0))
    ))
    with TestClient(dev_identity_app(dependencies)) as client:
        run_id = active_run_id(client)

        body = play_turn_and_wait(client, run_id)

        assert body["status"] == "failed"
        assert body["result"] is None
        assert body["error"] == {
            "kind": "model_timeout",
            "message": "Zeitlimit erreicht.",
            "timeout_seconds": 600.0,
        }
        assert client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"] == 1


def test_api_exposes_the_open_input_of_a_run_and_lets_a_new_turn_replace_a_failed_one(
    store,
) -> None:
    failing = FakeStoryGenerationPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg")))
    with TestClient(dev_identity_app(build_dependencies(store, story_port=failing))) as client:
        run_id = active_run_id(client)
        assert client.get(f"/api/v1/runs/{run_id}").json()["open_input"] is None

        failed = play_turn_and_wait(client, run_id, "Erster Versuch.")

        open_input = client.get(f"/api/v1/runs/{run_id}").json()["open_input"]
        assert open_input["input_id"] == failed["input_id"]
        assert open_input["status"] == "failed"
        assert open_input["error"]["kind"] == "model_failure"
        assert "result" not in open_input

        second = client.post(f"/api/v1/runs/{run_id}/turns", json={"player_input": "Zweiter."})
        assert second.status_code == 202
        archived = client.get(f"/api/v1/runs/{run_id}/inputs/{failed['input_id']}").json()
        assert archived["status"] == "archived"
        assert archived["error"] is None


def test_api_run_has_no_open_input_once_the_turn_is_done(client: TestClient) -> None:
    run_id = active_run_id(client)

    play_turn_and_wait(client, run_id)

    assert client.get(f"/api/v1/runs/{run_id}").json()["open_input"] is None


def test_api_hides_inputs_from_non_members_and_unknown_ids(
    client: TestClient, store
) -> None:
    run_id = active_run_id(client)
    body = play_turn_and_wait(client, run_id)

    unknown = client.get(f"/api/v1/runs/{run_id}/inputs/{uuid4()}")
    foreign_run = client.get(f"/api/v1/runs/{uuid4()}/inputs/{body['input_id']}")

    assert unknown.status_code == 404 and unknown.json()["error"] == "not_found"
    assert foreign_run.status_code == 404


def test_api_rejects_input_reads_for_a_non_member(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    body = play_turn_and_wait(client, run_id)
    run = store.runs[StableId(UUID(run_id))]
    store.runs[run.id] = replace(
        run, members=(GameRunMember("https://other", "other", GameRole.OWNER),)
    )

    response = client.get(f"/api/v1/runs/{run_id}/inputs/{body['input_id']}")

    assert response.status_code == 403
    assert response.json()["error"] == "not_a_run_member"


def test_api_start_fails_inputs_left_pending_by_the_previous_process(store) -> None:
    with TestClient(dev_identity_app(build_dependencies(store))) as first:
        run_id = active_run_id(first)
        run = store.load_run(StableId(UUID(run_id)))
        pending = store.inputs.create_pending(
            NewPlayerInput(StableId.new(), run.id, DEV_ISSUER, DEV_SUBJECT, "Verwaist.")
        )

    with TestClient(dev_identity_app(build_dependencies(store))) as second:
        body = second.get(f"/api/v1/runs/{run_id}/inputs/{pending.input_id.value}").json()

    assert body["status"] == "failed"
    assert body["error"] == {
        "kind": "interrupted",
        "message": "Durch Neustart des Backends abgebrochen",
        "timeout_seconds": None,
    }


def test_api_rejects_a_turn_against_a_draft_run(client: TestClient) -> None:
    draft = start_draft_run(client)

    response = client.post(
        f"/api/v1/runs/{draft['game_run']['id']}/turns",
        json={"player_input": "Ich öffne die Tür."},
    )

    assert response.status_code == 409
    assert response.json()["error"] == "run_not_active"


def test_api_rejects_a_turn_for_an_unknown_member(
    client: TestClient, store: MemoryGameStore
) -> None:
    run_id = StableId.new()
    timestamp = datetime.now(UTC)
    run = GameRun(
        id=run_id,
        name="Fremder Lauf",
        status=GameRunStatus.ACTIVE,
        current_revision=StateRevision(1),
        members=(
            GameRunMember(
                issuer="https://someone-else.example/realm",
                subject="someone-else",
                game_role=GameRole.OWNER,
            ),
        ),
        created_at=timestamp,
        updated_at=timestamp,
    )
    document = complete_state_document()
    document["game_state"]["run_id"] = str(run_id.value)  # type: ignore[index]
    state = game_from_api(GameDocument.model_validate(document)).state
    state = replace(state, run_id=run_id)
    store.create(run, state)

    response = client.post(
        f"/api/v1/runs/{run_id.value}/turns",
        json={"player_input": "Ich öffne die Tür."},
    )

    assert response.status_code == 403
    assert response.json()["error"] == "not_a_run_member"


def test_api_rejects_loading_a_run_for_an_unknown_member(
    client: TestClient, store: MemoryGameStore
) -> None:
    run_id = StableId.new()
    timestamp = datetime.now(UTC)
    run = GameRun(
        id=run_id,
        name="Fremder Lauf",
        status=GameRunStatus.ACTIVE,
        current_revision=StateRevision(1),
        members=(
            GameRunMember(
                issuer="https://someone-else.example/realm",
                subject="someone-else",
                game_role=GameRole.OWNER,
            ),
        ),
        created_at=timestamp,
        updated_at=timestamp,
    )
    document = complete_state_document()
    document["game_state"]["run_id"] = str(run_id.value)  # type: ignore[index]
    state = game_from_api(GameDocument.model_validate(document)).state
    state = replace(state, run_id=run_id)
    store.create(run, state)

    response = client.get(f"/api/v1/runs/{run_id.value}")

    assert response.status_code == 403
    assert response.json()["error"] == "not_a_run_member"


# --- Prompt profile: catalog, selection at creation, later adaptation ---


def test_prompt_profile_catalog_lists_every_category(client: TestClient) -> None:
    response = client.get("/api/v1/prompt-profile")

    assert response.status_code == 200
    body = response.json()
    assert body["package_id"] == "story.base"
    categories = {category["id"]: category for category in body["categories"]}
    assert "genre" in categories
    assert "control_mode" in categories  # informational, not caller-editable here

    length = categories["length"]
    assert length["default_option_id"] == "standard"
    assert {option["id"] for option in length["options"]} == {"short", "standard", "long"}
    assert all(option["description"] for option in length["options"])


def test_api_confirmed_run_reflects_an_explicit_prompt_profile(
    store: MemoryGameStore,
) -> None:
    with TestClient(dev_identity_app(build_dependencies(store))) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
                "control_mode": "director",
                "language": "en",
                "prompt_profile": {
                    "genre": "science_fiction",
                    "tone": "hopeful",
                    "prose_style": "concise",
                    "perspective": "third_person_omniscient",
                    "pacing": "fast",
                    "length": "long",
                    "player_agency": "cinematic",
                    "consequence": "harsh",
                    "challenge": "demanding",
                    "content_profile": "mature",
                },
            },
        ).json()
        confirmed = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "run_name": "Ein anderer Ton",
                "character_decisions": [],
                "item_decisions": [],
            },
        ).json()

        profile = confirmed["game_state"]["configuration"]["prompt_profile"]
        assert confirmed["game_state"]["configuration"]["language"] == "en"
        assert profile["genre"] == "science_fiction"
        assert profile["length"] == "long"
        assert profile["content_profile"] == "mature"
        # control_mode still comes from the dedicated field, not the profile:
        assert profile["control_mode"] == "director"


def _configuration_update(base_revision: int, **extra: object) -> dict[str, object]:
    return {
        "base_revision": base_revision,
        "language": "de",
        "prompt_profile": {
            "genre": "dark_fantasy",
            "prose_style": "balanced",
            "perspective": "third_person_limited",
            "pacing": "balanced",
            "length": "standard",
            "player_agency": "strict",
            "consequence": "balanced",
            "challenge": "balanced",
            "content_profile": "teen",
        },
        **extra,
    }


def test_api_switches_quests_and_keeps_the_value_when_it_is_not_sent(
    client: TestClient,
) -> None:
    run = start_draft_run(client)
    assert run["game_state"]["configuration"]["quests_enabled"] is True
    url = f"/api/v1/runs/{run['game_run']['id']}/configuration"

    values = [
        client.patch(url, json=_configuration_update(revision, **extra)).json()[
            "configuration"
        ]["quests_enabled"]
        for revision, extra in enumerate(
            (
                {"quests_enabled": False},
                {},
                {"quests_enabled": None},
                {"quests_enabled": True},
            ),
            start=1,
        )
    ]

    assert values == [False, False, False, True]


def test_api_starts_a_run_with_disabled_quests(store: MemoryGameStore) -> None:
    with TestClient(dev_identity_app(build_dependencies(store))) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
                "control_mode": "director",
                "quests_enabled": False,
            },
        ).json()
        confirmed = client.post(
            "/api/v1/runs", json={"proposal_id": proposal["proposal_id"]}
        ).json()

    assert confirmed["game_state"]["configuration"]["quests_enabled"] is False


def _propose(client: TestClient, **extra: object) -> dict:
    return client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
            "control_mode": "director",
            **extra,
        },
    ).json()


def test_api_shows_the_main_quest_and_stores_the_changed_title(
    client: TestClient,
) -> None:
    proposal = _propose(client)
    assert proposal["main_quest"] == {
        "title": "[Test] Quest",
        "description": "[Test] Ziel der Quest.",
        "stages": [{"text": "[Test] Quest", "target": 1}],
    }

    confirmed = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "main_quest": {"title": "Eigener Titel"},
        },
    ).json()

    (goal,) = confirmed["game_state"]["world"]["goals"]
    assert (goal["kind"], goal["status"]) == ("main", "open")
    assert (goal["title"], goal["description"]) == (
        "Eigener Titel",
        "[Test] Ziel der Quest.",
    )
    assert goal["owner_entity_ids"] == []
    assert (goal["started_at"], goal["ended_at"]) == (None, None)


def test_api_stores_the_changed_stages_of_the_main_quest(client: TestClient) -> None:
    proposal = _propose(client)

    confirmed = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "main_quest": {"stages": [{"text": "Siegel finden", "target": 3}]},
        },
    )

    assert confirmed.status_code == 201, confirmed.text
    (goal,) = confirmed.json()["game_state"]["world"]["goals"]
    assert goal["stages"] == [{"text": "Siegel finden", "target": 3, "entries": []}]


@pytest.mark.parametrize(
    "stages",
    [
        [],
        [{"text": " ", "target": 1}],
        [{"text": "x", "target": 6}],
        [{"text": "x" * 201, "target": 1}],
    ],
)
def test_api_rejects_invalid_stages(client: TestClient, stages: list) -> None:
    proposal = _propose(client)

    response = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "main_quest": {"stages": stages},
        },
    )

    assert response.status_code == 422, response.text


def test_api_proposes_no_main_quest_while_quests_are_disabled(
    client: TestClient,
) -> None:
    assert _propose(client, quests_enabled=False)["main_quest"] is None


@pytest.mark.parametrize(
    "main_quest",
    [{"title": "x" * 121}, {"description": "x" * 1001}, {"title": " "}],
)
def test_api_rejects_an_invalid_main_quest_text(
    client: TestClient, main_quest: dict[str, str]
) -> None:
    proposal = _propose(client)

    response = client.post(
        "/api/v1/runs",
        json={"proposal_id": proposal["proposal_id"], "main_quest": main_quest},
    )

    assert response.status_code == 422


def test_api_rejects_an_invalid_prompt_selection_without_calling_the_model(
    store: MemoryGameStore,
) -> None:
    with TestClient(
        dev_identity_app(
            build_dependencies(store, story_init_port=UnreachableStoryInitializationPort())
        )
    ) as client:
        response = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Ein Licht brennt, wo keines brennen sollte.",
                "control_mode": "director",
                "prompt_profile": {
                    "genre": "not_a_real_genre",
                    "tone": "balanced",
                    "prose_style": "balanced",
                    "perspective": "third_person_limited",
                    "pacing": "balanced",
                    "length": "standard",
                    "player_agency": "strict",
                    "consequence": "balanced",
                    "challenge": "balanced",
                    "content_profile": "teen",
                },
            },
        )

    assert response.status_code == 422
    assert response.json()["error"] == "invalid_prompt_selection"


def test_api_updates_a_runs_configuration_as_a_new_revision(client: TestClient) -> None:
    run = start_draft_run(client)
    run_id = run["game_run"]["id"]

    response = client.patch(
        f"/api/v1/runs/{run_id}/configuration",
        json={
            "base_revision": 1,
            "language": "en",
            "prompt_profile": {
                "genre": "science_fiction",
                "tone": "serious",
                "prose_style": "descriptive",
                "perspective": "third_person_omniscient",
                "pacing": "slow",
                "length": "long",
                "player_agency": "guided",
                "consequence": "forgiving",
                "challenge": "narrative",
                "content_profile": "family",
            },
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["revision"] == 2
    profile = body["configuration"]["prompt_profile"]
    assert profile["genre"] == "science_fiction"
    assert profile["length"] == "long"
    # control_mode/narrative_boundaries/prompt_package are preserved, not
    # supplied by the request:
    assert profile["control_mode"] == "director"
    assert body["configuration"]["narrative_boundaries"] == ["Keine sexualisierte Gewalt"]
    assert body["configuration"]["prompt_package_id"] == "story.base"


def _seeded_character_url(store: MemoryGameStore) -> str:
    seed_document(store, complete_state_document())
    return f"/api/v1/runs/{uuid_text('run-1')}/characters/{uuid_text('almas')}"


def test_api_edits_a_character_as_a_new_revision_without_a_turn(
    client: TestClient, store: MemoryGameStore
) -> None:
    url = _seeded_character_url(store)

    response = client.patch(
        url,
        json={
            "base_revision": 1,
            "description": "Sucht das magische Schwert.",
            "profile": {"gender": "male", "abilities": "liest alte Schriften"},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["revision"] == 2
    assert body["story"]["turns"] == complete_state_document()["game_state"]["story"]["turns"]
    almas = body["world"]["entities"][0]
    assert almas["description"] == "Sucht das magische Schwert."
    assert (almas["label"], almas["aliases"]) == ("Almas", [])
    assert almas["profile"] == {
        "age": "",
        "gender": "male",
        "appearance": "",
        "background": "",
        "traits": "",
        "abilities": "liest alte Schriften",
        "edited_by_user": True,
        "name_settled": False,
    }


def test_api_edits_name_and_aliases_of_a_character(
    client: TestClient, store: MemoryGameStore
) -> None:
    url = _seeded_character_url(store)

    def edit(revision: int, **body: object) -> tuple[str, list[str], bool]:
        response = client.patch(url, json={"base_revision": revision, **body})
        assert response.status_code == 200, response.text
        almas = response.json()["world"]["entities"][0]
        return almas["label"], almas["aliases"], almas["profile"]["name_settled"]

    assert edit(1, aliases=["Schwertsucher"]) == ("Almas", ["Schwertsucher"], False)
    assert edit(2, name=" Almas  Rhun ", aliases=["Almas", "almas", " "]) == (
        "Almas Rhun", ["Almas"], True,
    )
    assert edit(3) == ("Almas Rhun", ["Almas"], True)
    assert edit(4, aliases=[]) == ("Almas Rhun", [], True)


def test_api_rejects_a_character_edit_it_cannot_apply(
    client: TestClient, store: MemoryGameStore
) -> None:
    url = _seeded_character_url(store)
    dungeon = url.replace(uuid_text("almas"), uuid_text("dungeon"))
    nobody = url.replace(uuid_text("almas"), uuid_text("nobody"))

    def error(target: str, **body: object) -> tuple[int, str]:
        response = client.patch(target, json={"base_revision": 1, **body})
        return response.status_code, response.json().get("error", "")

    assert error(url, base_revision=7) == (409, "revision_conflict")
    assert error(dungeon, profile={"age": "alt"}) == (422, "domain_validation_failed")
    assert error(nobody) == (422, "domain_validation_failed")
    assert error(url, profile={"age": "x" * 301})[0] == 422
    assert error(url, profile={"gender": "er"})[0] == 422
    assert error(url, profile={"charisma": "hoch"})[0] == 422
    assert error(url, name="  ") == (422, "domain_validation_failed")
    assert error(url, name="x" * 101)[0] == 422
    assert error(url, aliases=["x" * 101])[0] == 422
    assert error(url, aliases=[f"Name {number}" for number in range(31)])[0] == 422
    assert error(dungeon, name="Halle") == (422, "domain_validation_failed")
    store.inputs.create_pending(
        NewPlayerInput(sid("open"), sid("run-1"), DEV_ISSUER, DEV_SUBJECT, "Weiter")
    )
    assert error(url) == (409, "turn_in_progress")


def test_api_rejects_a_configuration_update_against_a_stale_revision(
    client: TestClient,
) -> None:
    run = start_draft_run(client)
    run_id = run["game_run"]["id"]
    client.patch(
        f"/api/v1/runs/{run_id}/configuration",
        json={
            "base_revision": 1,
            "language": "de",
            "prompt_profile": {
                "genre": "science_fiction",
                "tone": "serious",
                "prose_style": "descriptive",
                "perspective": "third_person_omniscient",
                "pacing": "slow",
                "length": "long",
                "player_agency": "guided",
                "consequence": "forgiving",
                "challenge": "narrative",
                "content_profile": "family",
            },
        },
    )

    response = client.patch(
        f"/api/v1/runs/{run_id}/configuration",
        json={
            "base_revision": 1,
            "language": "de",
            "prompt_profile": {
                "genre": "fantasy",
                "tone": "serious",
                "prose_style": "descriptive",
                "perspective": "third_person_omniscient",
                "pacing": "slow",
                "length": "long",
                "player_agency": "guided",
                "consequence": "forgiving",
                "challenge": "narrative",
                "content_profile": "family",
            },
        },
    )

    assert response.status_code == 409
    assert response.json()["error"] == "revision_conflict"


def replay(client: TestClient, run_id: str, input_id: str, body: dict | None = None):
    return client.post(
        f"/api/v1/runs/{run_id}/inputs/{input_id}/replay",
        json={"player_input": None} if body is None else body,
    )


def test_api_replays_an_unchanged_input_in_the_background(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id, "Ich öffne die Tür.")
    play_turn_and_wait(client, run_id, "Ich gehe hinein.")

    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 202, response.text
    assert response.json() == {"input_id": first["input_id"], "status": "pending"}
    again = wait_for_input(client, run_id, first["input_id"])
    assert again["status"] == "done"
    state = again["result"]["state"]
    assert len(state["story"]["turns"]) == 1
    assert state["story"]["turns"][0]["input_id"] == first["input_id"]
    assert len(store.inputs.inputs) == 2  # no new row for the unchanged text
    assert state["revision"] == 5  # 1 -> 2 -> 3 turns, 4 rewind, 5 re-run


def test_api_replays_a_changed_input_as_a_new_one_and_archives_the_old(
    client: TestClient,
) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id, "Ich öffne die Tür.")

    response = replay(client, run_id, first["input_id"], {"player_input": "  Ich klopfe.  "})

    assert response.status_code == 202, response.text
    new_id = response.json()["input_id"]
    assert new_id != first["input_id"]
    done = wait_for_input(client, run_id, new_id)
    assert done["status"] == "done" and done["text"] == "Ich klopfe."
    assert [t["player_input"] for t in done["result"]["state"]["story"]["turns"]] == ["Ich klopfe."]
    old = client.get(f"/api/v1/runs/{run_id}/inputs/{first['input_id']}").json()
    assert old["status"] == "archived"


def test_api_keeps_a_character_the_same_from_the_start_through_turn_edit_and_replay(
    store: MemoryGameStore,
) -> None:
    class StartPort:
        def extract(self, call):
            return Success(
                opening_candidate(
                    entities=(
                        CandidateEntity(
                            "a", EntityKind.CHARACTER, "Brina", "Steht am Tor.",
                            profile=CandidateProfile(age="20", gender=Gender.FEMALE),
                        ),
                        CandidateEntity("b", EntityKind.CHARACTER, "Odo"),
                    )
                )
            )

    class TurnPort:
        """The first telling describes both characters, the second only Odo."""

        answers = iter(
            (
                {
                    "Brina": CandidateProfile(age="50", abilities="schwimmt"),
                    "Odo": CandidateProfile(age="um die 60", abilities="unbekannt"),
                },
                {"Odo": CandidateProfile(age="um die 70")},
            )
        )

        def extract(self, call):
            def handle(name: str) -> str:
                return re.search(rf"(e\d+) character {name}\b", call.request.world_state)[1]

            return Success(
                TurnChangeCandidate(
                    entity_updates=tuple(
                        CandidateEntityUpdate(handle(name), profile=profile)
                        for name, profile in next(self.answers).items()
                    )
                )
            )

    def characters(state: dict) -> dict[str, dict]:
        """Description and filled profile fields by name."""
        return {
            item["label"]: {"description": item["description"]}
            | {key: text for key, text in item["profile"].items() if text}
            for item in state["world"]["entities"]
        }

    dependencies = build_dependencies(
        store, extraction_port=StartPort(), turn_extraction_port=TurnPort()
    )
    with TestClient(dev_identity_app(dependencies)) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={
                "initial_prompt": "Brina und Odo erreichen den Turm.",
                "control_mode": "player",
                "controllable_characters": [
                    {"name": "Brina", "profile": {"age": "Mitte 30"}}
                ],
            },
        ).json()
        brina, odo = (item["id"] for item in proposal["world"]["entities"])
        draft = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "character_decisions": [
                    {"entity_id": brina, "role": "player"},
                    {"entity_id": odo, "role": "npc", "profile": {"traits": "wortkarg"}},
                ],
            },
        ).json()
        run = client.post(f"/api/v1/runs/{draft['game_run']['id']}/playthroughs").json()
        run_id = run["game_run"]["id"]
        assert characters(run["game_state"]) == {
            "Brina": {
                "description": "", "age": "Mitte 30", "gender": "female",
                "name_settled": True,
            },
            "Odo": {"description": "", "traits": "wortkarg"},
        }

        turn = play_turn_and_wait(client, run_id, "Wir überqueren den Fluss.")
        told = turn["result"]["state"]
        assert characters(told) == {
            "Brina": {
                "description": "", "age": "Mitte 30", "gender": "female",
                "abilities": "schwimmt", "name_settled": True,
            },
            "Odo": {"description": "", "age": "um die 60", "traits": "wortkarg"},
        }

        edited = client.patch(
            f"/api/v1/runs/{run_id}/characters/{brina}",
            json={
                "base_revision": told["revision"],
                "description": "Botin.",
                "profile": {"age": "Ende 30", "abilities": "schwimmt"},
            },
        )
        assert edited.status_code == 200

        assert replay(client, run_id, turn["input_id"]).status_code == 202
        again = wait_for_input(client, run_id, turn["input_id"])["result"]["state"]

    assert characters(again) == {
        "Brina": {
            "description": "Botin.", "age": "Ende 30", "abilities": "schwimmt",
            "edited_by_user": True, "name_settled": True,
        },
        "Odo": {"description": "", "age": "um die 70", "traits": "wortkarg"},
    }


def test_api_names_a_character_once_and_never_creates_it_twice(
    store: MemoryGameStore,
) -> None:
    """The shape of the duplicate in the second test game, then the user's name."""

    class StartPort:
        def extract(self, call):
            return Success(
                opening_candidate(
                    entities=(CandidateEntity("a", EntityKind.CHARACTER, "hagere Frau"),)
                )
            )

    class TurnPort:
        def extract(self, call):
            handle = re.search(r"(e\d+) character", call.request.world_state)[1]
            return Success(
                TurnChangeCandidate(
                    new_entities=(CandidateEntity("n1", EntityKind.CHARACTER, "Marte"),),
                    entity_updates=(CandidateEntityUpdate(handle, new_name="Marte"),),
                )
            )

    def characters(state: dict) -> list[tuple]:
        return [
            (item["label"], item["aliases"], item["profile"]["name_settled"])
            for item in state["world"]["entities"]
        ]

    dependencies = build_dependencies(
        store, extraction_port=StartPort(), turn_extraction_port=TurnPort()
    )
    with TestClient(dev_identity_app(dependencies)) as client:
        proposal = client.post(
            "/api/v1/runs/proposals",
            json={"initial_prompt": "Eine Frau wartet.", "control_mode": "director"},
        ).json()
        (stranger,) = (item["id"] for item in proposal["world"]["entities"])
        draft = client.post(
            "/api/v1/runs",
            json={
                "proposal_id": proposal["proposal_id"],
                "character_decisions": [{"entity_id": stranger, "role": "npc"}],
            },
        ).json()
        run = client.post(f"/api/v1/runs/{draft['game_run']['id']}/playthroughs").json()
        run_id = run["game_run"]["id"]
        assert characters(run["game_state"]) == [("hagere Frau", [], False)]

        turn = play_turn_and_wait(client, run_id, "Ich frage nach ihrem Namen.")
        told = turn["result"]["state"]
        assert characters(told) == [("Marte", ["hagere Frau"], True)]

        edited = client.patch(
            f"/api/v1/runs/{run_id}/characters/{stranger}",
            json={"base_revision": told["revision"], "name": "Marta", "aliases": ["Botin"]},
        )
        assert characters(edited.json()) == [("Marta", ["Botin"], True)]

        assert replay(client, run_id, turn["input_id"]).status_code == 202
        again = wait_for_input(client, run_id, turn["input_id"])["result"]["state"]

    # The rewind keeps the user's name; the turn's name is only an alias now.
    assert characters(again) == [("Marta", ["Botin", "Marte"], True)]


def test_api_replay_accepts_an_empty_body_as_unchanged(client: TestClient) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)

    response = client.post(f"/api/v1/runs/{run_id}/inputs/{first['input_id']}/replay", json={})

    assert response.status_code == 202
    assert response.json()["input_id"] == first["input_id"]


def test_api_replays_a_failed_input_without_a_rewind(store) -> None:
    failing = FakeStoryGenerationPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg")))
    with TestClient(dev_identity_app(build_dependencies(store, story_port=failing))) as client:
        run_id = active_run_id(client)
        failed = play_turn_and_wait(client, run_id, "Erster Versuch.")

        response = replay(client, run_id, failed["input_id"], {"player_input": "Zweiter."})

        assert response.status_code == 202
        assert response.json()["input_id"] != failed["input_id"]
        assert client.get(f"/api/v1/runs/{run_id}/inputs/{failed['input_id']}").json()[
            "status"
        ] == "archived"
        assert client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"] == 1


def test_api_replay_is_rejected_while_a_turn_is_pending(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)
    run = store.load_run(StableId(UUID(run_id)))
    store.inputs.create_pending(
        NewPlayerInput(StableId.new(), run.id, DEV_ISSUER, DEV_SUBJECT, "Läuft noch.")
    )

    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 409
    assert response.json()["error"] == "turn_in_progress"
    assert client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"] == 2


def test_api_replay_is_rejected_for_a_run_with_several_members(
    client: TestClient, store
) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)
    run = store.runs[StableId(UUID(run_id))]
    store.runs[run.id] = replace(
        run, members=(*run.members, GameRunMember("https://x", "friend", GameRole.PLAYER))
    )

    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 409
    assert response.json()["error"] == "rewind_multiplayer"


def test_api_replay_is_rejected_for_an_inactive_run(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)
    run = store.runs[StableId(UUID(run_id))]
    store.runs[run.id] = replace(run, status=GameRunStatus.DRAFT)

    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 409
    assert response.json()["error"] == "run_not_active"


def test_api_replay_reports_unknown_and_archived_inputs_as_not_found(
    client: TestClient,
) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)
    assert replay(client, run_id, first["input_id"], {"player_input": "Anders"}).status_code == 202
    wait_for_input(client, run_id, first["input_id"])

    for input_id in (str(uuid4()), first["input_id"]):
        response = replay(client, run_id, input_id)
        assert response.status_code == 404
        assert response.json()["error"] == "input_not_found"


def test_api_replay_is_rejected_for_a_non_member(client: TestClient, store) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)
    run = store.runs[StableId(UUID(run_id))]
    store.runs[run.id] = replace(
        run, members=(GameRunMember("https://other", "other", GameRole.OWNER),)
    )

    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 403
    assert response.json()["error"] == "not_a_run_member"


def test_api_replay_reports_a_lost_revision_race(client: TestClient, store, monkeypatch) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)

    def lost(request):
        raise GameStateConflictError("Revision")

    monkeypatch.setattr(store, "rewind", lost)
    response = replay(client, run_id, first["input_id"])

    assert response.status_code == 409
    assert response.json()["error"] == "revision_conflict"


def test_api_replay_starts_no_turn_when_the_rewind_fails(
    client: TestClient, store, monkeypatch
) -> None:
    run_id = active_run_id(client)
    first = play_turn_and_wait(client, run_id)

    def lost(request):
        raise GameStateConflictError("Revision")

    monkeypatch.setattr(store, "rewind", lost)
    replay(client, run_id, first["input_id"])

    assert store.inputs.inputs[StableId(UUID(first["input_id"]))].status is PlayerInputStatus.DONE
    assert client.get(f"/api/v1/runs/{run_id}").json()["open_input"] is None


def test_api_reports_a_proposal_without_continuation_options() -> None:
    from story_game.application.llm import InitialStoryText

    class NoOptionsInitializationPort:
        def generate(self, call):
            return Success(InitialStoryText("[Test] Eröffnung.", ()))

    store = MemoryGameStore()
    dependencies = build_dependencies(store, story_init_port=NoOptionsInitializationPort())
    with TestClient(dev_identity_app(dependencies)) as client:
        response = client.post(
            "/api/v1/runs/proposals",
            json={"initial_prompt": "Ein Licht brennt.", "control_mode": "director"},
        )

        assert response.status_code == 201
        assert response.json()["continuation"]["options"] == []


def test_api_reports_a_finished_turn_without_continuation_options() -> None:
    from story_game.application.llm import StoryGenerationData

    store = MemoryGameStore()
    story = FakeStoryGenerationPort(Success(StoryGenerationData("[Test] Das Ende.", ())))
    with TestClient(dev_identity_app(build_dependencies(store, story_port=story))) as client:
        run_id = active_run_id(client)

        body = play_turn_and_wait(client, run_id)

        assert body["status"] == "done"
        assert body["result"]["continuation"]["options"] == []
