"""Game start end to end: proposal, extraction, item-by-item approval."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import count

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application import Success
from story_game.application.diagnostics import ProposalItemDropped, ProposalOrigin
from story_game.application.initial_world_extraction import ExtractInitialWorldState
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    InitialExtractionPromptSelectionResolver,
    WorldInitializationCandidate,
)
from story_game.application.propose_game_run import ProposeGameRun, ProposeGameRunRequest
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_initialization import GeneratedStoryOpening
from story_game.domain import (
    ActorRole,
    EntityKind,
    RelationKind,
    StoryInitialization,
    StoryState,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import test_initial_world_extraction as support
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_propose_game_run import RecordingProposalStore
from tests.ids import sid
from story_game.application.initialize_story import build_initialize_story
from story_game.application.world_approval.approve_initial_world import ApproveInitialWorld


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


def stoffgewebe_candidate() -> WorldInitializationCandidate:
    return WorldInitializationCandidate(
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
        suggested_title="Greifbare Wärme",
    )


def test_a_start_with_two_owners_of_one_item_still_yields_a_proposal() -> None:
    diagnostics = FakeDiagnosticsLog()
    numbers = count(1)
    new_id = lambda: sid(f"flow-{next(numbers)}")  # noqa: E731
    extractor = support.RecordingExtractor(Success(stoffgewebe_candidate()))
    initializer = build_initialize_story(
        FixedOpening(),
        ExtractInitialWorldState(
            InitialExtractionPromptSelectionResolver(
                FilePromptPackageCatalog(support.PROMPT_ROOT)
            ),
            support.FixedConfigurationResolver(),
            extractor,
            diagnostics=diagnostics,
        ),
        diagnostics,
        approve_world=ApproveInitialWorld(
            diagnostics=diagnostics,
            approve_world_changes=build_approve_world_changes(new_id, diagnostics),
        ),
    )
    store = RecordingProposalStore()

    result = ProposeGameRun(initializer, store).apply(
        ProposeGameRunRequest(
            support.configuration("third_person_omniscient", "director"),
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

    candidate = WorldInitializationCandidate(
        entities=(
            CandidateEntity(
                "Ich", EntityKind.CHARACTER, "Ich", "Der Erzähler/Beobachter der Szene."
            ),
            CandidateEntity("Wohnzimmer", EntityKind.LOCATION, "Wohnzimmer"),
        ),
        links=(CandidateLink("Ich", "Wohnzimmer", RelationKind.LOCATED_IN),),
        scene_refs=("Wohnzimmer",),
        suggested_title="Ein Abend",
    )
    numbers = count(1)
    new_id = lambda: sid(f"seed-{next(numbers)}")  # noqa: E731
    initializer = build_initialize_story(
        FixedOpening(),
        ExtractInitialWorldState(
            InitialExtractionPromptSelectionResolver(
                FilePromptPackageCatalog(support.PROMPT_ROOT)
            ),
            support.FixedConfigurationResolver(),
            support.RecordingExtractor(Success(candidate)),
        ),
        approve_world=ApproveInitialWorld(
            approve_world_changes=build_approve_world_changes(new_id)
        ),
    )

    result = ProposeGameRun(initializer, RecordingProposalStore()).apply(
        ProposeGameRunRequest(
            support.configuration("first_person", "player"),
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
    initializer = build_initialize_story(
        FixedOpening(),
        ExtractInitialWorldState(
            InitialExtractionPromptSelectionResolver(
                FilePromptPackageCatalog(support.PROMPT_ROOT)
            ),
            support.FixedConfigurationResolver(),
            support.RecordingExtractor(Success(stoffgewebe_candidate())),
        ),
        approve_world=Recording(
            approve_world_changes=build_approve_world_changes(
                lambda: sid(f"seen-{next(numbers)}")
            )
        ),
    )

    propose = ProposeGameRun(initializer, RecordingProposalStore())
    propose.apply(
        ProposeGameRunRequest(
            support.configuration("third_person_omniscient", "director"),
            "Eva und Lora im Wohnzimmer.",
            RunInitiator("https://identity.example/story", "user-1"),
        )
    )

    assert narrations == ["Eva und Lora sitzen im Wohnzimmer."]
