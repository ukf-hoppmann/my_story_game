from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    InitializedStory,
    ProposedMainQuest,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import LLMError, LLMErrorKind, TurnChangeCandidate
from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.application.story_turn_context_errors import (
    ContextSelectionError,
    ContextSelectionErrorKind,
)
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.application.diagnostics import (
    MainQuestCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.main_quest.derive_main_quest import DeriveMainQuestRequest
from story_game.application.turn_call_pool import TurnCallPool
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from story_game.application.initialize_story import (
    InitializeStoryRequest,
    build_initialize_story,
)
from story_game.application.story_initialization import GeneratedStoryOpening
from story_game.domain import (
    EntityKind,
    GameConfiguration,
    PromptProfile,
    StoryInitialization,
    StableId,
    StoryState,
    WorldEntity,
    WorldState,
)


class RecordingOperation:
    def __init__(self, result) -> None:
        self.result = result
        self.requests = []

    def apply(self, request):
        self.requests.append(request)
        return self.result


class PassThroughReconciliation:
    def apply(self, request):
        return Success(request.world)


def configuration() -> GameConfiguration:
    return GameConfiguration(
        "de",
        PromptProfile(
            genre="fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective="first_person",
            pacing="balanced",
            control_mode="player",
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        (),
        "story.base",
        "1",
    )


def extraction(candidate: TurnChangeCandidate | None = None) -> Success:
    return Success(
        ExtractedTurnChanges(
            candidate or TurnChangeCandidate(),
            TurnExtractionProjection("leer", {}, {}, {}),
        )
    )


QUEST = ProposedMainQuest("Den Schatz finden", "Er liegt im Dungeon.")


def initializer(  # type: ignore[no-untyped-def]
    story_generation,
    world_extraction,
    approve_world=None,
    reconcile_seed=None,
    draft_main_quest=None,
    diagnostics=NullDiagnosticsLog(),
):
    return build_initialize_story(
        story_generation,
        world_extraction,
        draft_main_quest or RecordingOperation(Success(QUEST)),
        diagnostics,
        turn_schedule=FixedTurnSchedulePolicy(),
        approve_world=approve_world or RecordingOperation(Success(WorldState())),
        reconcile_seed=reconcile_seed or PassThroughReconciliation(),
    )


def test_orchestrates_story_then_world_and_returns_both_transient_states() -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht in den Dungeon.",
            "Maren betritt den Dungeon.",
            datetime(2026, 8, 10, tzinfo=UTC),
        )
    )
    world = WorldState()
    story_generation = RecordingOperation(
        Success(
            GeneratedStoryOpening(
                story, ("Weitergehen", "Umkehren"), suggested_title="Der Dungeon"
            )
        )
    )
    candidate = TurnChangeCandidate()
    world_extraction = RecordingOperation(extraction(candidate))
    approve_world = RecordingOperation(Success(world))
    seed = ControllableCharacterSeed("Maren")

    result = initializer(
        story_generation, world_extraction, approve_world=approve_world
    ).apply(
        InitializeStoryRequest(
            configuration(), "Maren geht in den Dungeon.", (seed,)
        )
    )

    assert result == Success(
        InitializedStory(
            story, world, "Der Dungeon", ("Weitergehen", "Umkehren"), QUEST
        )
    )
    assert story_generation.requests[0].initial_prompt == "Maren geht in den Dungeon."
    request = world_extraction.requests[0]
    assert request.world == WorldState()
    assert request.controlled_entity_ids == ()
    assert request.configuration == configuration()
    assert request.narration == "Maren betritt den Dungeon."
    assert request.opening is True
    assert isinstance(request.pool, TurnCallPool)
    assert approve_world.requests[0].narration == "Maren betritt den Dungeon."
    assert approve_world.requests[0].candidate is candidate


def test_does_not_extract_when_story_generation_fails() -> None:
    error = StoryInitializationError(
        StoryInitializationErrorKind.MODEL_FAILURE,
        StoryInitializationStage.STORY_GENERATION,
        "Story-Modell nicht erreichbar.",
    )
    story_generation = RecordingOperation(Failure(error))
    world_extraction = RecordingOperation(Success(WorldState()))

    result = initializer(story_generation, world_extraction).apply(
        InitializeStoryRequest(
            configuration(), "Maren geht los.", (ControllableCharacterSeed("Maren"),)
        )
    )

    assert result == Failure(error)
    assert world_extraction.requests == []


@pytest.mark.parametrize(
    ("failure", "kind"),
    [
        (
            StoryTurnError(
                StoryTurnErrorKind.INVALID_MODEL_RESPONSE,
                "Kein JSON.",
                LLMError(LLMErrorKind.INVALID_RESPONSE, "Kein JSON."),
            ),
            StoryInitializationErrorKind.INVALID_MODEL_RESPONSE,
        ),
        (
            StoryTurnError(
                StoryTurnErrorKind.MODEL_TIMEOUT,
                "Zu langsam.",
                LLMError(LLMErrorKind.TIMEOUT, "Zu langsam."),
            ),
            StoryInitializationErrorKind.MODEL_FAILURE,
        ),
        (
            StoryTurnError(StoryTurnErrorKind.INVALID_CONFIGURATION, "Paket fehlt."),
            StoryInitializationErrorKind.INVALID_CONFIGURATION,
        ),
        (
            ContextSelectionError(
                ContextSelectionErrorKind.UNKNOWN_CONTROLLED_ENTITY, "Unbekannt."
            ),
            StoryInitializationErrorKind.INVALID_CONFIGURATION,
        ),
    ],
)
def test_an_extraction_failure_becomes_a_world_extraction_failure(failure, kind) -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht los.", "Maren geht los.", datetime(2026, 8, 10, tzinfo=UTC)
        )
    )
    approve_world = RecordingOperation(Success(WorldState()))

    result = initializer(
        RecordingOperation(Success(GeneratedStoryOpening(story))),
        RecordingOperation(Failure(failure)),
        approve_world=approve_world,
    ).apply(InitializeStoryRequest(configuration(), "Maren geht los."))

    assert result == Failure(
        StoryInitializationError(
            kind,
            StoryInitializationStage.WORLD_EXTRACTION,
            failure.message,
            getattr(failure, "cause", None),
        )
    )
    assert approve_world.requests == []


def test_the_extraction_runs_before_the_approval() -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht los.", "Maren geht los.", datetime(2026, 8, 10, tzinfo=UTC)
        )
    )
    order: list[str] = []

    class Step(RecordingOperation):
        def __init__(self, name, result) -> None:
            super().__init__(result)
            self.name = name

        def apply(self, request):
            order.append(self.name)
            return super().apply(request)

    result = initializer(
        Step("story", Success(GeneratedStoryOpening(story))),
        Step("extraction", extraction()),
        approve_world=Step("approval", Success(WorldState())),
    ).apply(InitializeStoryRequest(configuration(), "Maren geht los."))

    assert isinstance(result, Success)
    assert order == ["story", "extraction", "approval"]


def test_an_approval_failure_is_returned_without_a_partial_result() -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht los.", "Maren geht los.", datetime(2026, 8, 10, tzinfo=UTC)
        )
    )
    error = StoryInitializationError(
        StoryInitializationErrorKind.DOMAIN_REJECTION,
        StoryInitializationStage.WORLD_EXTRACTION,
        "Freigabe nicht möglich.",
    )

    result = initializer(
        RecordingOperation(Success(GeneratedStoryOpening(story))),
        RecordingOperation(
            extraction()
        ),
        approve_world=RecordingOperation(Failure(error)),
    ).apply(InitializeStoryRequest(configuration(), "Maren geht los."))

    assert result == Failure(error)


def test_reconciles_the_seed_with_the_approved_world_before_returning() -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Ich betrete den Dungeon.",
            "Ich betrete den Dungeon.",
            datetime(2026, 8, 10, tzinfo=UTC),
        )
    )
    approved = WorldState()
    reconciled = WorldState(
        entities=(
            WorldEntity(StableId.new(), EntityKind.CHARACTER, "Maren"),
        )
    )
    approve_world = RecordingOperation(Success(approved))
    reconcile_seed = RecordingOperation(Success(reconciled))
    seed = ControllableCharacterSeed("Maren")

    result = initializer(
        RecordingOperation(Success(GeneratedStoryOpening(story, ()))),
        RecordingOperation(
            extraction()
        ),
        approve_world=approve_world,
        reconcile_seed=reconcile_seed,
    ).apply(InitializeStoryRequest(configuration(), "Ich betrete den Dungeon.", (seed,)))

    assert isinstance(result, Success)
    assert result.data.world_state is reconciled
    request = reconcile_seed.requests[0]
    assert request.world is approved
    assert request.controllable_characters == (seed,)
    assert request.configuration == configuration()


def test_a_failed_reconciliation_fails_the_initialization() -> None:
    error = StoryInitializationError(
        StoryInitializationErrorKind.DOMAIN_REJECTION,
        StoryInitializationStage.WORLD_EXTRACTION,
        "Ungültig.",
    )
    story = StoryState(
        initialization=StoryInitialization("A", "A", datetime(2026, 8, 10, tzinfo=UTC))
    )

    result = initializer(
        RecordingOperation(Success(GeneratedStoryOpening(story, ()))),
        RecordingOperation(
            extraction()
        ),
        reconcile_seed=RecordingOperation(Failure(error)),
    ).apply(
        InitializeStoryRequest(configuration(), "A", (ControllableCharacterSeed("Maren"),))
    )

    assert result == Failure(error)


def _opening() -> RecordingOperation:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht los.", "Maren betritt den Dungeon.", datetime(2026, 8, 10, tzinfo=UTC)
        )
    )
    return RecordingOperation(Success(GeneratedStoryOpening(story)))


def _start(initialize, configured=None, seeds=()):
    return initialize.apply(
        InitializeStoryRequest(configured or configuration(), "Maren geht los.", seeds)
    )


def test_the_main_quest_is_drafted_from_the_prompt_and_the_opening() -> None:
    draft = RecordingOperation(Success(QUEST))
    seeds = (ControllableCharacterSeed("Maren"), ControllableCharacterSeed("Alma"))
    director = replace(
        configuration(),
        prompt_profile=replace(
            configuration().prompt_profile,
            control_mode="director",
            perspective="third_person_omniscient",
        ),
    )

    result = _start(
        initializer(_opening(), RecordingOperation(extraction()), draft_main_quest=draft),
        director,
        seeds,
    )

    assert isinstance(result, Success)
    assert result.data.main_quest == QUEST
    assert draft.requests == [
        DeriveMainQuestRequest(
            configuration=director,
            initial_prompt="Maren geht los.",
            summaries=(),
            recent_turns=(),
            narration="Maren betritt den Dungeon.",
            player_characters=("Maren", "Alma"),
            ended_quests=(),
        )
    ]


def test_without_quests_no_main_quest_is_drafted() -> None:
    draft = RecordingOperation(Success(QUEST))

    result = _start(
        initializer(_opening(), RecordingOperation(extraction()), draft_main_quest=draft),
        replace(configuration(), quests_enabled=False),
    )

    assert isinstance(result, Success)
    assert result.data.main_quest is None
    assert draft.requests == []


def test_a_failed_main_quest_is_logged_and_the_proposal_still_exists() -> None:
    error = StoryTurnError(
        StoryTurnErrorKind.MODEL_TIMEOUT,
        "Zu langsam.",
        LLMError(LLMErrorKind.TIMEOUT, "Zu langsam."),
    )
    diagnostics = FakeDiagnosticsLog()

    result = _start(
        initializer(
            _opening(),
            RecordingOperation(extraction()),
            draft_main_quest=RecordingOperation(Failure(error)),
            diagnostics=diagnostics,
        )
    )

    assert isinstance(result, Success)
    assert result.data.main_quest is None
    assert MainQuestCallFailed("main_quest_next", "model_timeout") in diagnostics.recorded


def test_a_failed_extraction_fails_the_start_despite_a_drafted_quest() -> None:
    error = StoryTurnError(
        StoryTurnErrorKind.MODEL_TIMEOUT,
        "Zu langsam.",
        LLMError(LLMErrorKind.TIMEOUT, "Zu langsam."),
    )

    result = _start(
        initializer(_opening(), RecordingOperation(Failure(error)))
    )

    assert isinstance(result, Failure)
    assert result.error.stage is StoryInitializationStage.WORLD_EXTRACTION
