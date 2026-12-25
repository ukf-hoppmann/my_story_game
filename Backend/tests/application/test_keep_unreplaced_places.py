"""A character keeps its place unless the turn names a new one (TASK-102, rule 5)."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application.approve_world_changes import (
    ApprovedWorldChanges,
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import DropCause, ProposalOrigin
from story_game.application.llm import (
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddLink,
    EntityKind,
    EntityLink,
    InvariantCode,
    RelationKind,
    RemoveLink,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

MAREN = sid("maren")
WYRM = sid("wyrm")
MILL = sid("mill")
YARD = sid("yard")
LAMP = sid("lamp")
AT_MILL = sid("at-mill")
WYRM_AT_MILL = sid("wyrm-at-mill")
LAMP_AT_MILL = sid("lamp-at-mill")
HANDLES = {"e1": MAREN, "e2": WYRM, "e3": MILL, "e4": YARD, "e5": LAMP}
LINKS = {"l1": AT_MILL, "l2": WYRM_AT_MILL, "l3": LAMP_AT_MILL}
PLACE_KEPT = InvariantCode.PLACE_WITHOUT_REPLACEMENT


def world() -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                MAREN, EntityKind.CHARACTER, "Maren", actor=ActorProfile(ActorRole.NEUTRAL)
            ),
            WorldEntity(WYRM, EntityKind.CREATURE, "Wurm"),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
            WorldEntity(YARD, EntityKind.LOCATION, "Hof"),
            WorldEntity(LAMP, EntityKind.ITEM, "Lampe"),
        ),
        links=(
            EntityLink(AT_MILL, MAREN, MILL, RelationKind.LOCATED_IN),
            EntityLink(WYRM_AT_MILL, WYRM, MILL, RelationKind.LOCATED_IN),
            EntityLink(LAMP_AT_MILL, LAMP, MILL, RelationKind.LOCATED_IN),
        ),
    )


def approve(**areas) -> ApprovedWorldChanges:
    numbers = count(1)
    current = world()
    changes = (
        ApproveWorldChanges(lambda: sid(f"new-{next(numbers)}"), FakeDiagnosticsLog())
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=TurnChangeCandidate(**areas),
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                link_handles=LINKS,
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return changes


def removed(changes: ApprovedWorldChanges) -> list:
    return [i.operation.link_id for i in changes.operations if isinstance(i.operation, RemoveLink)]


@pytest.mark.parametrize(
    "areas",
    [
        {},
        {"added_links": (CandidateLink("e2", "e4", RelationKind.LOCATED_IN),)},
        {"added_links": (CandidateLink("e1", "e9", RelationKind.LOCATED_IN),)},
        {"added_links": (CandidateLink("e1", "e5", RelationKind.POSSESSES),)},
    ],
)
def test_without_a_new_place_the_old_one_stays(areas) -> None:
    changes = approve(removed_links=(CandidateRemoval("l1"),), **areas)

    assert removed(changes) == []
    assert ("removed_links", DropCause.INVARIANT, PLACE_KEPT) in [
        (d.area, d.cause, d.code) for d in changes.dropped
    ]


def test_a_creature_keeps_its_place_too() -> None:
    changes = approve(removed_links=(CandidateRemoval("l2"),))

    assert removed(changes) == []


def test_a_move_is_still_approved_as_a_pair() -> None:
    changes = approve(
        removed_links=(CandidateRemoval("l1"),),
        added_links=(CandidateLink("e1", "e4", RelationKind.LOCATED_IN),),
    )

    assert removed(changes) == [AT_MILL]
    assert any(isinstance(i.operation, AddLink) for i in changes.operations)
    assert changes.dropped == ()


def test_a_new_place_that_is_no_location_still_drops_both() -> None:
    changes = approve(
        removed_links=(CandidateRemoval("l1"),),
        added_links=(CandidateLink("e1", "e5", RelationKind.LOCATED_IN),),
    )

    assert removed(changes) == []
    assert PLACE_KEPT not in [d.code for d in changes.dropped]


def test_an_item_may_lose_its_place() -> None:
    changes = approve(removed_links=(CandidateRemoval("l3"),))

    assert removed(changes) == [LAMP_AT_MILL]
