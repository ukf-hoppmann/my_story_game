"""Facts and entities know since which turn they are active (TASK-096)."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Success
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.llm import CandidateFact, TurnChangeCandidate
from story_game.application.reconcile_seed_character import (
    ReconcileSeedCharacter,
    ReconcileSeedCharacterRequest,
)
from story_game.domain import (
    EntityKind,
    Fact,
    ReactivateEntity,
    ReactivateFact,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.test_approve_initial_world import approve, character, item
from tests.application.test_reconcile_seed_character import configuration
from tests.application.test_returning_items import back
from tests.application.whereabouts_world import CUP, Run, new_item, proposal
from tests.ids import sid


def since(world: WorldState, label: str) -> StorySequence | None:
    return next(e for e in world.entities if e.label == label).active_since


def test_an_entry_without_a_number_is_old() -> None:
    assert WorldEntity(sid("e"), EntityKind.ITEM, "Lampe").active_since is None
    assert Fact(sid("f"), "Die Lampe brennt.").active_since is None


def test_reactivating_starts_anew() -> None:
    lamp = WorldEntity(
        sid("e"), EntityKind.ITEM, "Lampe",
        inactive_at=StorySequence(3), active_since=StorySequence(1),
    )
    fact = Fact(
        sid("f"), "Die Lampe brennt.",
        inactive_at=StorySequence(3), active_since=StorySequence(1),
    )
    world = WorldState(entities=(lamp,), facts=(fact,))

    world = world.apply_operation(ReactivateEntity(lamp.id, StorySequence(7)))
    world = world.apply_operation(ReactivateFact(fact.id, StorySequence(8)))

    assert world.entity(lamp.id).active_since == StorySequence(7)
    assert world.fact(fact.id).active_since == StorySequence(8)


def test_what_a_turn_creates_gets_its_number() -> None:
    run = Run(
        proposal(
            new_entities=(new_item("n1", "Lampe"),),
            added_facts=(CandidateFact("Die Lampe brennt.", "n1"),),
        )
    )

    assert since(run.after, "Lampe") == StorySequence(3)
    assert run.after.facts[-1].active_since == StorySequence(3)


def test_a_returned_item_starts_anew() -> None:
    run = back()

    assert run.after.entity(CUP).active_since == StorySequence(3)


def test_the_opening_counts_as_turn_one() -> None:
    result, _ = approve(
        TurnChangeCandidate(
            new_entities=(character("c1", "Mira"), item("i1", "Lampe")),
            added_facts=(CandidateFact("Die Lampe brennt.", "i1"),),
        )
    )

    assert {e.active_since for e in result.entities} == {StorySequence(1)}
    assert [f.active_since for f in result.facts] == [StorySequence(1)]


def test_a_seed_character_the_opening_did_not_name_counts_from_turn_one() -> None:
    result = ReconcileSeedCharacter().apply(
        ReconcileSeedCharacterRequest(
            configuration(), WorldState(), (ControllableCharacterSeed("Mira"),)
        )
    )

    assert isinstance(result, Success)
    assert since(result.data, "Mira") == StorySequence(1)
