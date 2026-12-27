"""What is left behind when the scene moves on stops counting (STORY-024)."""

from __future__ import annotations

from dataclasses import replace

from story_game.domain import (
    DeactivateEntity,
    EntityLink,
    RelationKind,
    WorldState,
)
from tests.application.whereabouts_world import (
    DAGGER,
    GUILD,
    Run,
    located,
    new_item,
    possesses,
    proposal,
    tavern,
)
from tests.ids import sid

LEFT = {"Truhe", "Münze"}
MOVE = {"scene": ("e5",)}


def inactive(run: Run) -> set[str]:
    return {e.label for e in run.after.entities if e.inactive_at is not None}


def dagger_in_the_guild() -> WorldState:
    world = tavern()
    lying = EntityLink(sid("extra"), DAGGER, GUILD, RelationKind.LOCATED_IN)
    others = tuple(link for link in world.links if link.target_id != DAGGER)
    return replace(world, links=(*others, lying))


def test_what_lies_at_the_left_scene_goes_with_what_it_holds() -> None:
    run = Run(proposal(**MOVE))

    assert inactive(run) == LEFT
    assert [type(o) for o in run.changes.expired] == [DeactivateEntity] * 2
    assert run.changes.dropped == ()


def test_what_is_put_down_in_the_same_turn_goes_too() -> None:
    run = Run(proposal(removed=("l2",), added=(located("e6", "e4"),), **MOVE))

    assert inactive(run) == LEFT | {"Becher"}


def test_what_is_taken_along_stays() -> None:
    run = Run(proposal(removed=("l4",), added=(possesses("e1", "e8"),), **MOVE))

    assert inactive(run) == set()


def test_a_new_item_lies_at_the_new_scene_and_stays() -> None:
    run = Run(proposal(new_entities=(new_item("n1", "Beutel"),), **MOVE))

    assert inactive(run) == LEFT
    assert run.whereabouts("Beutel") == [("located_in", "Die Gilde")]


def test_what_lies_elsewhere_is_untouched() -> None:
    run = Run(proposal(**MOVE), dagger_in_the_guild())

    assert inactive(run) == LEFT


def test_nothing_goes_while_the_scene_stays() -> None:
    assert inactive(Run(proposal(scene=("e5", "e4")))) == set()
    assert inactive(Run(proposal(scene=("e4",)))) == set()
    assert inactive(Run(proposal())) == set()


def test_without_a_turn_number_or_the_rule_nothing_goes() -> None:
    assert inactive(Run(proposal(**MOVE), sequence=None)) == set()
    assert inactive(Run(proposal(**MOVE), scene_item_expiry=None)) == set()
