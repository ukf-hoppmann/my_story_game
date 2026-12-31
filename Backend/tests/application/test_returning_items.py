"""A left item comes back instead of being made anew (STORY-024)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateRemoval,
    ObsoleteEntry,
    ObsoleteReason,
)
from story_game.application.world_tidying.models import TidyProposal
from story_game.domain import (
    InactiveReason,
    ReactivateEntity,
    StorySequence,
    WorldState,
)
from tests.application.whereabouts_world import (
    CHEST,
    CUP,
    Run,
    located,
    new_item,
    possesses,
    proposal,
    tavern,
)
from tests.ids import sid

RETURNED = DropCause.RETURNED
BACK = [("new_entities", 0, RETURNED)]


def left_cup(*, scene: str = "Die Schenke") -> WorldState:
    """The cup lies in the tavern and counts no longer; the story is at ``scene``."""
    world = tavern()
    cup_in_tavern = replace(
        world,
        entities=tuple(
            replace(e, inactive_at=StorySequence(2), aliases=("Pokal",))
            if e.label == "Becher"
            else e
            for e in world.entities
        ),
        links=tuple(
            replace(
                link,
                source_id=CUP,
                target_id=world.links[0].target_id,
                kind=world.links[0].kind,
            )
            if link.id == sid("l-jorin-cup")
            else link
            for link in world.links
        ),
    )
    places = {e.label: e.id for e in world.entities}
    return replace(cup_in_tavern, scene_location_ids=(places[scene],))


def back(*new, world=None, **more) -> Run:
    items = new or (new_item("n1", "Becher"),)
    return Run(proposal(new_entities=items, **more), world or left_cup())


def reactivated(run: Run) -> list:
    return [
        o.operation.entity_id
        for o in run.changes.operations
        if isinstance(o.operation, ReactivateEntity)
    ]


@pytest.mark.parametrize("label", ["Becher", "pokal"])
def test_the_left_item_is_active_again_where_it_lay(label) -> None:
    run = back(new_item("n1", label))

    assert run.dropped == BACK
    assert reactivated(run) == [CUP]
    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]
    assert [e for e in run.after.entities if e.label.casefold() == "pokal"] == []


def test_it_comes_back_when_the_scene_returns_to_its_place() -> None:
    run = back(world=left_cup(scene="Die Gilde"), scene=("e4",))

    assert run.dropped == BACK
    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]


def test_it_stays_away_while_the_scene_is_elsewhere() -> None:
    run = back(world=left_cup(scene="Die Gilde"))

    assert run.dropped == []
    assert reactivated(run) == []
    cups = [e for e in run.after.entities if e.label == "Becher"]
    assert [cup.inactive_at is None for cup in cups] == [False, True]


def test_what_points_at_the_new_one_points_at_it() -> None:
    run = back(added=(possesses("e2", "n1"),))

    assert run.dropped == BACK
    assert run.whereabouts("Becher") == [("possesses", "Wirt")]


def test_two_new_ones_of_the_name_bring_back_one() -> None:
    run = back(new_item("n1", "Becher"), new_item("n2", "Becher"))

    assert run.dropped == [*BACK, ("new_entities", 1, RETURNED)]
    assert reactivated(run) == [CUP]


def test_a_name_the_new_one_brings_becomes_an_alias() -> None:
    run = back(new_item("n1", "Becher", aliases=("Humpen",)))

    assert run.named("Becher").aliases == ("Pokal", "Humpen")


def test_an_active_item_of_the_name_comes_first() -> None:
    world = left_cup()
    other = replace(world.entities[-1], id=sid("cup-2"), label="Becher")
    world = replace(world, entities=(*world.entities, other))

    run = back(world=world)

    assert run.dropped == [("new_entities", 0, DropCause.DUPLICATE_NAME)]
    assert reactivated(run) == []


def test_what_the_same_proposal_uses_up_does_not_come_back() -> None:
    run = Run(
        proposal(
            new_entities=(new_item("n1", "Becher"),),
            deactivated_entities=(CandidateRemoval("e6"),),
            added=(possesses("e2", "n1"),),
        )
    )

    assert reactivated(run) == []


def test_a_new_place_moves_the_returned_item() -> None:
    run = back(added=(located("n1", "e8"),))

    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]


def test_without_the_rule_a_new_item_is_made() -> None:
    run = Run(proposal(new_entities=(new_item("n1", "Becher"),)), left_cup(), returning_items=None)

    assert run.dropped == []
    assert reactivated(run) == []


def owned_cup(
    *, scene: str, reason: InactiveReason | None = InactiveReason.TIDIED
) -> WorldState:
    """Jorin, who is in the tavern, still has the cup on record; it counts no
    longer. The story is at ``scene``."""
    world = tavern()
    places = {e.label: e.id for e in world.entities}
    return replace(
        world,
        entities=tuple(
            replace(e, inactive_at=StorySequence(2), inactive_reason=reason)
            if e.id == CUP
            else e
            for e in world.entities
        ),
        scene_location_ids=(places[scene],),
    )


def test_it_comes_back_when_its_former_owner_is_in_the_scene() -> None:
    run = back(world=owned_cup(scene="Die Schenke"))

    assert run.dropped == BACK
    assert reactivated(run) == [CUP]
    assert run.whereabouts("Becher") == [("possesses", "Jorin")]


def test_it_stays_away_while_its_former_owner_is_elsewhere() -> None:
    run = back(world=owned_cup(scene="Die Gilde"))

    assert reactivated(run) == []


def test_it_comes_back_when_the_former_owner_arrives_in_the_scene() -> None:
    run = back(
        world=owned_cup(scene="Die Gilde"),
        removed=("l1",),
        added=(located("e1", "e5"),),
    )

    assert reactivated(run) == [CUP]


def gone_for(world: WorldState, reason: InactiveReason | None) -> WorldState:
    return replace(
        world,
        entities=tuple(
            replace(e, inactive_reason=reason) if e.id == CUP else e
            for e in world.entities
        ),
    )


@pytest.mark.parametrize(
    "reason", [InactiveReason.LEFT, InactiveReason.TIDIED, None]
)
def test_what_was_not_used_up_comes_back_to_its_place(reason) -> None:
    run = back(world=gone_for(left_cup(), reason))

    assert reactivated(run) == [CUP]
    assert run.after.entity(CUP).inactive_reason is None


@pytest.mark.parametrize(
    "world",
    [
        pytest.param(gone_for(left_cup(), InactiveReason.USED_UP), id="lying"),
        pytest.param(
            owned_cup(scene="Die Schenke", reason=InactiveReason.USED_UP), id="owned"
        ),
    ],
)
def test_what_was_used_up_never_comes_back(world) -> None:
    run = back(world=world)

    assert reactivated(run) == []
    assert run.dropped == []


@pytest.mark.parametrize("reason", [InactiveReason.LEFT, None])
def test_only_what_was_tidied_comes_back_through_its_owner(reason) -> None:
    run = back(world=owned_cup(scene="Die Schenke", reason=reason))

    assert reactivated(run) == []


def test_every_way_of_leaving_is_remembered() -> None:
    used_up = Run(proposal(deactivated_entities=(CandidateRemoval("e6"),)))
    left = Run(proposal(scene=("e5",)))
    tidied = Run(
        proposal(),
        tidying=TidyProposal(
            (ObsoleteEntry("i1", ObsoleteReason.DONE),), {"i1": CUP}
        ),
    )

    assert used_up.after.entity(CUP).inactive_reason is InactiveReason.USED_UP
    assert left.after.entity(CHEST).inactive_reason is InactiveReason.LEFT
    assert tidied.after.entity(CUP).inactive_reason is InactiveReason.TIDIED
