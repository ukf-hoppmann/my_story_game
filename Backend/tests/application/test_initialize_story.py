from __future__ import annotations

from datetime import UTC, datetime

from story_game.application import Failure, Success
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    InitializedStory,
)
from story_game.application.initial_world_extraction import (
    InitialWorldExtraction,
)
from story_game.application.llm import WorldInitializationCandidate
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


def initializer(  # type: ignore[no-untyped-def]
    story_generation,
    world_extraction,
    approve_world=None,
    reconcile_seed=None,
):
    return build_initialize_story(
        story_generation,
        world_extraction,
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
    candidate = WorldInitializationCandidate()
    world_extraction = RecordingOperation(
        Success(InitialWorldExtraction(candidate, "Titel der Extraktion"))
    )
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
        InitializedStory(story, world, "Der Dungeon", ("Weitergehen", "Umkehren"))
    )
    assert story_generation.requests[0].initial_prompt == "Maren geht in den Dungeon."
    extraction_request = world_extraction.requests[0]
    assert extraction_request.story_state is story
    assert extraction_request.controllable_characters == (seed,)
    assert not hasattr(extraction_request, "initial_prompt")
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


def test_returns_extraction_failure_without_a_partial_initialized_result() -> None:
    story = StoryState(
        initialization=StoryInitialization(
            "Maren geht los.",
            "Maren geht los.",
            datetime(2026, 8, 10, tzinfo=UTC),
        )
    )
    error = StoryInitializationError(
        StoryInitializationErrorKind.INVALID_MODEL_RESPONSE,
        StoryInitializationStage.WORLD_EXTRACTION,
        "Extraction lieferte kein JSON.",
    )

    result = initializer(
        RecordingOperation(Success(GeneratedStoryOpening(story))),
        RecordingOperation(Failure(error)),
    ).apply(
        InitializeStoryRequest(
            configuration(), "Maren geht los.", (ControllableCharacterSeed("Maren"),)
        )
    )

    assert result == Failure(error)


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
        Step(
            "extraction",
            Success(InitialWorldExtraction(WorldInitializationCandidate(), "Titel")),
        ),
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
            Success(InitialWorldExtraction(WorldInitializationCandidate(), "Titel"))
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
            Success(InitialWorldExtraction(WorldInitializationCandidate(), "Titel"))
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
            Success(InitialWorldExtraction(WorldInitializationCandidate(), "Titel"))
        ),
        reconcile_seed=RecordingOperation(Failure(error)),
    ).apply(
        InitializeStoryRequest(configuration(), "A", (ControllableCharacterSeed("Maren"),))
    )

    assert result == Failure(error)
