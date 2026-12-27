"""What lies on an item, and a new item without whereabouts (STORY-024)."""

from __future__ import annotations

from dataclasses import replace

from story_game.application.diagnostics import CleanCause, DropCause
from story_game.application.llm import CandidateEntity, CandidateItemType
from story_game.domain import AddLink, EntityKind, WorldState
from tests.application.whereabouts_world import (
    TAVERN,
    Run,
    located,
    new_item,
    possesses,
    proposal,
    tavern,
)

PLACED = CleanCause.PLACED_IN_SCENE
ROOM = CandidateEntity("n9", EntityKind.LOCATION, "Der Keller")


def table(**more):
    return new_item("n2", "Tisch", item_type=CandidateItemType.SCENERY, **more)


# ---------------------------------------------- put on or into an item


def test_what_lies_on_an_item_takes_its_place() -> None:
    run = Run(proposal(removed=("l2",), added=(located("e6", "e8"),)))

    assert run.dropped == []
    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]
    assert run.cleaned == [("added_links", 0, PLACED)]


def test_what_lies_on_a_carried_item_goes_to_its_owner() -> None:
    run = Run(proposal(added=(located("e6", "e7"),), removed=("l2",)))

    assert run.whereabouts("Becher") == [("possesses", "Jorin")]


def test_what_lies_on_scenery_is_at_the_scene_before_the_turn() -> None:
    run = Run(
        proposal(
            removed=("l2",),
            added=(located("e6", "n2"),),
            scene=("e5",),
            new_entities=(table(),),
        )
    )

    assert run.dropped == [("new_entities", 0, DropCause.NOT_A_THING)]
    assert [
        o.operation.link.target_id
        for o in run.changes.operations
        if isinstance(o.operation, AddLink)
    ] == [TAVERN]


def test_a_chain_of_items_ends_at_the_lowest_one() -> None:
    run = Run(
        proposal(added=(located("n1", "n2"), located("n2", "e8")),
                 new_entities=(new_item("n1", "Löffel"), new_item("n2", "Teller")))
    )

    assert run.whereabouts("Löffel") == [("located_in", "Die Schenke")]
    assert run.whereabouts("Teller") == [("located_in", "Die Schenke")]


def test_items_on_each_other_fall_to_the_scene() -> None:
    run = Run(
        proposal(added=(located("n1", "n2"), located("n2", "n1")),
                 new_entities=(new_item("n1", "Löffel"), new_item("n2", "Teller")))
    )

    assert run.whereabouts("Löffel") == [("located_in", "Die Schenke")]
    assert run.whereabouts("Teller") == [("located_in", "Die Schenke")]


def test_without_any_scene_nothing_is_translated() -> None:
    world = replace(tavern(), scene_location_ids=())
    run = Run(
        proposal(removed=("l2",), added=(located("e6", "n2"),), new_entities=(table(),)),
        world,
    )

    assert run.whereabouts("Becher") == [("possesses", "Jorin")]


# ---------------------------------------------- new without whereabouts


def test_a_new_item_without_whereabouts_lies_at_the_new_scene() -> None:
    run = Run(
        proposal(new_entities=(new_item("n1", "Beutel"), ROOM), scene=("n9",))
    )

    assert run.dropped == []
    assert run.whereabouts("Beutel") == [("located_in", "Der Keller")]
    assert run.cleaned == [("new_entities", 0, PLACED)]


def test_without_a_new_scene_it_lies_at_the_previous_one() -> None:
    run = Run(
        proposal(
            new_entities=(new_item("n1", "Beutel"),),
            added=(possesses("e4", "n1"),),
        )
    )

    assert run.whereabouts("Beutel") == [("located_in", "Die Schenke")]


def test_a_new_item_with_a_whereabouts_is_not_placed() -> None:
    run = Run(
        proposal(new_entities=(new_item("n1", "Beutel"),), added=(possesses("e2", "n1"),))
    )

    assert run.whereabouts("Beutel") == [("possesses", "Wirt")]
    assert run.cleaned == []


def test_without_any_scene_a_new_item_stays_nowhere() -> None:
    run = Run(proposal(new_entities=(new_item("n1", "Beutel"),)), WorldState())

    assert run.whereabouts("Beutel") == []


def test_both_rules_can_be_left_out() -> None:
    candidate = proposal(
        added=(located("e6", "e8"),),
        removed=("l2",),
        new_entities=(new_item("n1", "Beutel"),),
    )

    run = Run(candidate, item_places=None, place_new_items=None)

    assert run.whereabouts("Becher") == [("possesses", "Jorin")]
    assert run.whereabouts("Beutel") == []
