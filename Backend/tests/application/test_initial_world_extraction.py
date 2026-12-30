from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from story_game.application import Failure, Success
from story_game.application.initialization_errors import StoryInitializationErrorKind
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.initial_world_extraction import (
    ExtractInitialWorldState,
    ExtractInitialWorldStateRequest,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    GenerationConfiguration,
    GenerationOptions,
    InitialExtractionPromptSelectionResolver,
    LLMError,
    LLMErrorKind,
    ModelSelection,
    WorldInitializationCandidate,
)
from story_game.domain import (
    EntityKind,
    GameConfiguration,
    PromptProfile,
    RelationKind,
    StoryInitialization,
    StoryState,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog


PROMPT_ROOT = Path(__file__).parents[2] / "prompts"


class FixedConfigurationResolver:
    def resolve(self, task):
        assert task.value == "extraction"
        return Success(
            GenerationConfiguration(
                ModelSelection("lmstudio", "extractor"),
                GenerationOptions(temperature=0.1),
            )
        )


class RecordingExtractor:
    def __init__(self, result) -> None:
        self.result = result
        self.call = None

    def extract(self, call):
        self.call = call
        return self.result


def configuration(
    perspective: str = "first_person",
    control_mode: str = "player",
) -> GameConfiguration:
    return GameConfiguration(
        language="de",
        prompt_profile=PromptProfile(
            genre="dark_fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective=perspective,
            pacing="balanced",
            control_mode=control_mode,
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=("Keine sexualisierte Gewalt",),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


def story_state() -> StoryState:
    return StoryState(
        initialization=StoryInitialization(
            "Dieser Prompt darf nicht extrahiert werden.",
            "Maren und Alma betreten den alten Dungeon.",
            datetime(2026, 8, 10, tzinfo=UTC),
        )
    )


def player_character() -> ControllableCharacterSeed:
    return ControllableCharacterSeed("Maren", "Eine vorsichtige Kartografin.")


def operation(
    extractor: RecordingExtractor,
    now=lambda: datetime(2026, 8, 19, 12, 0, tzinfo=UTC),
) -> ExtractInitialWorldState:
    return ExtractInitialWorldState(
        InitialExtractionPromptSelectionResolver(
            FilePromptPackageCatalog(PROMPT_ROOT)
        ),
        FixedConfigurationResolver(),
        extractor,
        now=now,
    )


def test_returns_the_candidate_unchanged_and_prepares_the_call_without_a_seed() -> None:
    """Extraction only asks the model; the candidate is approved elsewhere.

    Even with a ``controllable_characters`` seed the model request carries no
    player-character concept, and nothing is built, validated or dropped here
    (see ``approve_initial_world.py``).
    """
    candidate = WorldInitializationCandidate(
        entities=(
            CandidateEntity("maren", EntityKind.CHARACTER, "Maren"),
            CandidateEntity("alma", EntityKind.CHARACTER, "Alma"),
            CandidateEntity("dungeon", EntityKind.LOCATION, "Alter Dungeon"),
        ),
        links=(
            CandidateLink("maren", "dungeon", RelationKind.LOCATED_IN),
            CandidateLink("alma", "unbekannt", RelationKind.LOCATED_IN),
        ),
        facts=(CandidateFact("Alma begleitet Maren.", "alma"),),
        scene_refs=("fehlt",),
    )
    extractor = RecordingExtractor(Success(candidate))

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration(), story_state(), (player_character(),)
        )
    )

    assert isinstance(result, Success)
    assert result.data.candidate.new_entities == candidate.entities
    assert result.data.candidate.added_links == candidate.links
    assert result.data.candidate.added_facts == candidate.facts
    assert [item.reference for item in result.data.candidate.scene] == ["fehlt"]
    request = extractor.call.request
    assert request.opening_narration == story_state().initialization.narration
    assert not hasattr(request, "controllable_characters")
    assert request.perspective == "first_person"
    assert request.control_mode == "player"
    assert len(request.system_prompts) == 1
    assert "player_character" not in request.system_prompts[0]
    assert "unbestätigten Vorschlagsresultat" not in request.system_prompts[0]
    assert "Dieser Prompt darf nicht extrahiert werden." not in repr(request)
    assert not hasattr(request, "initial_prompt")
    assert not hasattr(request, "genre")
    assert not hasattr(request, "world_state")


def test_director_mode_without_a_seed_extracts_freely() -> None:
    extractor = RecordingExtractor(Success(WorldInitializationCandidate()))

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration("third_person_omniscient", "director"), story_state()
        )
    )

    assert isinstance(result, Success)
    request = extractor.call.request
    assert len(request.system_prompts) == 1
    assert "player_character" not in request.system_prompts[0]


def test_duplicate_controllable_character_names_are_rejected_before_the_model_call() -> None:
    extractor = RecordingExtractor(Success(WorldInitializationCandidate()))
    maren = ControllableCharacterSeed("Maren")
    duplicate = ControllableCharacterSeed("MAREN")

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration("third_person_omniscient", "director"),
            story_state(),
            (maren, duplicate),
        )
    )

    assert isinstance(result, Failure)
    assert (
        result.error.kind
        is StoryInitializationErrorKind.DUPLICATE_CONTROLLABLE_CHARACTER
    )
    assert extractor.call is None


def test_player_mode_with_more_than_one_seed_is_rejected_before_the_model_call() -> None:
    extractor = RecordingExtractor(Success(WorldInitializationCandidate()))
    maren = ControllableCharacterSeed("Maren")
    jonas = ControllableCharacterSeed("Jonas")

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(configuration(), story_state(), (maren, jonas))
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.MISSING_PLAYER_CHARACTER
    assert extractor.call is None


def test_requires_an_opening_before_calling_the_model() -> None:
    extractor = RecordingExtractor(Success(WorldInitializationCandidate()))

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration(), StoryState(), (player_character(),)
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.INVALID_CONFIGURATION
    assert extractor.call is None


def test_suggested_title_is_passed_through_unchanged_when_present() -> None:
    extractor = RecordingExtractor(
        Success(WorldInitializationCandidate(suggested_title="Der alte Dungeon"))
    )

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration(), story_state(), (player_character(),)
        )
    )

    assert isinstance(result, Success)
    assert result.data.suggested_title == "Der alte Dungeon"


@pytest.mark.parametrize("blank_title", ["", "   "], ids=["empty", "whitespace"])
def test_blank_suggested_title_falls_back_to_a_timestamped_default(
    blank_title: str,
) -> None:
    extractor = RecordingExtractor(
        Success(WorldInitializationCandidate(suggested_title=blank_title))
    )
    fixed_now = datetime(2026, 8, 19, 14, 30, tzinfo=UTC)

    result = operation(extractor, now=lambda: fixed_now).apply(
        ExtractInitialWorldStateRequest(
            configuration(), story_state(), (player_character(),)
        )
    )

    assert isinstance(result, Success)
    assert result.data.suggested_title == "Neue Geschichte – 19.08.2026 14:30"


def test_invalid_model_response_remains_visible_without_retry() -> None:
    cause = LLMError(LLMErrorKind.INVALID_RESPONSE, "Kein gültiges JSON")
    extractor = RecordingExtractor(Failure(cause))

    result = operation(extractor).apply(
        ExtractInitialWorldStateRequest(
            configuration(), story_state(), (player_character(),)
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.INVALID_MODEL_RESPONSE
    assert result.error.cause is cause
    assert extractor.call is not None
