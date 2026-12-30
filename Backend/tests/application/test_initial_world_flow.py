"""Game start end to end: proposal, extraction, item-by-item approval."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import count
import threading
import time

import pytest

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application import Failure, Success
from story_game.application.diagnostics import (
    NullDiagnosticsLog,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.initialization_errors import (
    StoryInitializationErrorKind,
    StoryInitializationStage,
)
from story_game.application.extract_story_turn_changes import (
    build_extract_story_turn_changes,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    ExtractionPart,
    ExtractionPromptSelectionResolver,
    LLMError,
    LLMErrorKind,
    TurnChangeCandidate,
)
from story_game.application.propose_game_run import ProposeGameRun, ProposeGameRunRequest
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_initialization import GeneratedStoryOpening
from story_game.domain import (
    ActorRole,
    EntityKind,
    GameConfiguration,
    PromptProfile,
    RelationKind,
    StoryInitialization,
    StoryState,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application.test_extract_story_turn_changes import (
    FixedConfigurationResolver,
    PROMPT_ROOT,
    RecordingExtractor,
)
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.helpers.opening_candidate import opening_candidate
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_propose_game_run import RecordingProposalStore
from tests.ids import sid
from story_game.application.initialize_story import build_initialize_story
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from tests.application.main_quest_double import NEXT_QUEST, derive_operation
from story_game.application.world_approval.approve_initial_world import ApproveInitialWorld


def configuration(
    perspective: str = "first_person", control_mode: str = "player"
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
        narrative_boundaries=(),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


def extraction(extractor, parts: int = 1, diagnostics=NullDiagnosticsLog()):
    return build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
        FixedConfigurationResolver(),
        extractor,
        diagnostics,
        parts=parts,
    )


def start(
    extract_changes,
    approve_world,
    diagnostics=NullDiagnosticsLog(),
    calls=3,
    deriver=None,
):
    return build_initialize_story(
        FixedOpening(),
        extract_changes,
        DraftMainQuest(derive_operation(deriver)),
        diagnostics,
        turn_schedule=FixedTurnSchedulePolicy(calls),
        approve_world=approve_world,
    )


class FixedOpening:
    def apply(self, request):
        return Success(
            GeneratedStoryOpening(
                StoryState(
                    initialization=StoryInitialization(
                        request.initial_prompt,
                        "Eva und Lora sitzen im Wohnzimmer.",
                        datetime(2026, 12, 21, tzinfo=UTC),
                    )
                ),
                suggested_title="Greifbare Wärme",
            )
        )


def stoffgewebe_candidate() -> TurnChangeCandidate:
    return opening_candidate(
        entities=(
            CandidateEntity("Eva", EntityKind.CHARACTER, "Eva"),
            CandidateEntity("Lora", EntityKind.CHARACTER, "Lora"),
            CandidateEntity("Narrator", EntityKind.CHARACTER, "Narrator"),
            CandidateEntity("Wohnzimmer", EntityKind.LOCATION, "Wohnzimmer"),
            CandidateEntity("Couch", EntityKind.LOCATION, "Couch"),
            CandidateEntity("Stoffgewebe", EntityKind.ITEM, "Stoffgewebe"),
        ),
        links=(
            CandidateLink("Eva", "Couch", RelationKind.LOCATED_IN),
            CandidateLink("Lora", "Couch", RelationKind.LOCATED_IN),
            CandidateLink("Narrator", "Wohnzimmer", RelationKind.LOCATED_IN),
            CandidateLink(
                "Eva", "Stoffgewebe", RelationKind.POSSESSES, 1,
                "Eva trägt das Stoffgewebe.",
            ),
            CandidateLink(
                "Lora", "Stoffgewebe", RelationKind.POSSESSES, 1,
                "Lora trägt das Stoffgewebe.",
            ),
        ),
        facts=(
            CandidateFact(
                "Die Luft im Wohnzimmer ist kühl und staubig nach dem Nachmittag.",
                "Wohnzimmer",
            ),
            CandidateFact(
                "Eva und Lora sitzen dicht nebeneinander auf der Couch.", "Eva"
            ),
        ),
        scene_refs=("Wohnzimmer",),
    )


def test_a_start_with_two_owners_of_one_item_still_yields_a_proposal() -> None:
    diagnostics = FakeDiagnosticsLog()
    numbers = count(1)
    new_id = lambda: sid(f"flow-{next(numbers)}")  # noqa: E731
    extractor = RecordingExtractor(Success(stoffgewebe_candidate()))
    initializer = start(
        extraction(extractor, diagnostics=diagnostics),
        diagnostics=diagnostics,
        approve_world=ApproveInitialWorld(
            diagnostics=diagnostics,
            approve_world_changes=build_approve_world_changes(new_id, diagnostics),
        ),
    )
    store = RecordingProposalStore()

    result = ProposeGameRun(initializer, store).apply(
        ProposeGameRunRequest(
            configuration("third_person_omniscient", "director"),
            "Eva und Lora im Wohnzimmer.",
            RunInitiator("https://identity.example/story", "user-1"),
        )
    )

    assert isinstance(result, Success)
    proposal = result.data
    world = proposal.world_state
    assert [entity.label for entity in world.entities] == [
        "Eva", "Lora", "Narrator", "Wohnzimmer", "Couch", "Stoffgewebe",
    ]
    characters = [e for e in world.entities if e.kind is EntityKind.CHARACTER]
    assert all(e.actor.role is ActorRole.NEUTRAL for e in characters)
    assert len(world.facts) == 2
    assert [link.kind for link in world.links] == [
        *[RelationKind.LOCATED_IN] * 3, RelationKind.POSSESSES,
    ]
    stoffgewebe = world.entities[5]
    assert [
        link.source_id for link in world.links if link.target_id == stoffgewebe.id
    ] == [world.entities[1].id]
    assert world.primary_scene_location() == world.entities[3].id
    assert proposal.suggested_title == "Greifbare Wärme"
    assert len(store.saved) == 1
    events = [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]
    assert [(e.cause.value) for e in events] == ["superseded"]
    assert {e.proposal for e in events} == {ProposalOrigin.INITIAL_WORLD}


def test_first_person_seed_replaces_the_model_narrator_in_the_proposal() -> None:
    from story_game.application.initialization_models import ControllableCharacterSeed

    candidate = opening_candidate(
        entities=(
            CandidateEntity(
                "Ich", EntityKind.CHARACTER, "Ich", "Der Erzähler/Beobachter der Szene."
            ),
            CandidateEntity("Wohnzimmer", EntityKind.LOCATION, "Wohnzimmer"),
        ),
        links=(CandidateLink("Ich", "Wohnzimmer", RelationKind.LOCATED_IN),),
        scene_refs=("Wohnzimmer",),
    )
    numbers = count(1)
    new_id = lambda: sid(f"seed-{next(numbers)}")  # noqa: E731
    initializer = start(
        extraction(RecordingExtractor(Success(candidate))),
        approve_world=ApproveInitialWorld(
            approve_world_changes=build_approve_world_changes(new_id)
        ),
    )

    result = ProposeGameRun(initializer, RecordingProposalStore()).apply(
        ProposeGameRunRequest(
            configuration("first_person", "player"),
            "Ich sitze im Wohnzimmer.",
            RunInitiator("https://identity.example/story", "user-1"),
            (ControllableCharacterSeed("Maren", "Eine Reisende."),),
        )
    )

    assert isinstance(result, Success)
    proposal = result.data
    characters = [e for e in proposal.world_state.entities if e.kind is EntityKind.CHARACTER]
    assert [(e.label, e.description, e.aliases) for e in characters] == [
        ("Maren", "Eine Reisende.", ("Ich",))
    ]
    assert characters[0].actor.role is ActorRole.NEUTRAL
    assert proposal.suggested_player_entity_ids == (characters[0].id,)
    assert [link.kind for link in proposal.world_state.links] == [RelationKind.LOCATED_IN]


def test_the_game_start_passes_the_opening_to_the_approval() -> None:
    narrations = []

    class Recording(ApproveInitialWorld):
        def apply(self, request):
            narrations.append(request.narration)
            return super().apply(request)

    numbers = count(1)
    initializer = start(
        extraction(RecordingExtractor(Success(stoffgewebe_candidate()))),
        approve_world=Recording(
            approve_world_changes=build_approve_world_changes(
                lambda: sid(f"seen-{next(numbers)}")
            )
        ),
    )

    propose = ProposeGameRun(initializer, RecordingProposalStore())
    propose.apply(
        ProposeGameRunRequest(
            configuration("third_person_omniscient", "director"),
            "Eva und Lora im Wohnzimmer.",
            RunInitiator("https://identity.example/story", "user-1"),
        )
    )

    assert narrations == ["Eva und Lora sitzen im Wohnzimmer."]


class StartExtractor:
    """Answers every part with its share of the world; some parts fail."""

    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.calls = []
        self.running = self.most = 0
        self._lock = threading.Lock()

    def extract(self, call):
        parts = call.request.parts
        with self._lock:
            self.calls.append(call)
            self.running += 1
            self.most = max(self.most, self.running)
            fails = ExtractionPart.FACTS in parts and self.failures > 0
            self.failures -= int(fails)
        time.sleep(0.02)
        with self._lock:
            self.running -= 1
        if fails:
            return Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
        answer = stoffgewebe_candidate()
        return Success(
            TurnChangeCandidate(
                new_entities=answer.new_entities
                if ExtractionPart.ENTITIES in parts
                else (),
                added_links=answer.added_links
                if ExtractionPart.RELATIONS in parts
                else (),
                added_facts=answer.added_facts if ExtractionPart.FACTS in parts else (),
                scene=answer.scene if ExtractionPart.ENTITIES in parts else (),
            )
        )


def propose(extractor, parts: int, calls: int = 3, deriver=None):
    numbers = count(1)
    store = RecordingProposalStore()
    initializer = start(
        extraction(extractor, parts),
        approve_world=ApproveInitialWorld(
            approve_world_changes=build_approve_world_changes(
                lambda: sid(f"parts-{next(numbers)}")
            )
        ),
        calls=calls,
        deriver=deriver,
    )
    result = ProposeGameRun(initializer, store).apply(
        ProposeGameRunRequest(
            configuration("third_person_omniscient", "director"),
            "Eva und Lora im Wohnzimmer.",
            RunInitiator("https://identity.example/story", "user-1"),
        )
    )
    return result, store


@pytest.mark.parametrize("parts", [1, 2, 3])
@pytest.mark.parametrize("calls", [1, 3])
def test_the_start_is_split_and_limited_like_a_turn(parts: int, calls: int) -> None:
    extractor = StartExtractor()

    result, _ = propose(extractor, parts, calls)

    assert isinstance(result, Success)
    assert len(extractor.calls) == parts
    assert extractor.most <= calls
    opening = (
        FilePromptPackageCatalog(PROMPT_ROOT)
        .load("story.base", "1")
        .task("worldstate_extraction_opening")
        .text
    )
    assert all(opening in call.request.system_prompts for call in extractor.calls)
    assert len(result.data.world_state.entities) == 6
    assert len(result.data.world_state.links) == 4
    assert len(result.data.world_state.facts) == 2


@pytest.mark.parametrize("parts", [2, 3])
def test_a_part_that_fails_once_is_retried(parts: int) -> None:
    result, _ = propose(StartExtractor(failures=1), parts)

    assert isinstance(result, Success)


@pytest.mark.parametrize("parts", [1, 2, 3])
def test_a_part_that_keeps_failing_yields_no_proposal(parts: int) -> None:
    result, store = propose(StartExtractor(failures=2), parts)

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.MODEL_FAILURE
    assert result.error.stage is StoryInitializationStage.WORLD_EXTRACTION
    assert not store.saved


class CountingDeriver:
    """Counts itself into the calls that run at the same time."""

    def __init__(self, extractor: StartExtractor) -> None:
        self.extractor = extractor
        self.calls = []

    def derive(self, call):
        extractor = self.extractor
        with extractor._lock:
            self.calls.append(call)
            extractor.running += 1
            extractor.most = max(extractor.most, extractor.running)
        time.sleep(0.02)
        with extractor._lock:
            extractor.running -= 1
        return Success(NEXT_QUEST)


@pytest.mark.parametrize("calls", [1, 4])
def test_the_main_quest_call_shares_the_limit_of_the_start(calls: int) -> None:
    extractor = StartExtractor()
    deriver = CountingDeriver(extractor)

    result, store = propose(extractor, 3, calls, deriver)

    assert isinstance(result, Success)
    assert result.data.main_quest == NEXT_QUEST
    assert len(deriver.calls) == 1
    assert extractor.most <= calls
