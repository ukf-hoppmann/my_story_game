"""An item the turn uses is not retired (TASK-102, rule 4)."""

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
    CandidateCondition,
    CandidateConditionLifetime,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    DeactivateEntity,
    EntityKind,
    EntityLink,
    InvariantCode,
    RelationKind,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

MAREN = sid("maren")
MILL = sid("mill")
LAMP = sid("lamp")
ROPE = sid("rope")
HELD = sid("held")
HANDLES = {"e1": MAREN, "e2": MILL, "e3": LAMP, "e4": ROPE}


def world() -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                MAREN, EntityKind.CHARACTER, "Maren", actor=ActorProfile(ActorRole.NEUTRAL)
            ),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
            WorldEntity(LAMP, EntityKind.ITEM, "Lampe"),
            WorldEntity(ROPE, EntityKind.ITEM, "Seil"),
        ),
        links=(EntityLink(HELD, MAREN, LAMP, RelationKind.POSSESSES),),
    )


def approve(**areas) -> ApprovedWorldChanges:
    numbers = count(1)
    current = world()
    changes = (
        ApproveWorldChanges(lambda: sid(f"new-{next(numbers)}"), FakeDiagnosticsLog())
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=TurnChangeCandidate(
                    deactivated_entities=(CandidateRemoval("e3"),), **areas
                ),
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                link_handles={"l1": HELD},
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return changes


def retired(changes: ApprovedWorldChanges) -> bool:
    return any(isinstance(item.operation, DeactivateEntity) for item in changes.operations)


def momentary() -> CandidateCondition:
    return CandidateCondition("flackert", lifetime=CandidateConditionLifetime.MOMENTARY)


@pytest.mark.parametrize(
    "areas",
    [
        {"entity_updates": (CandidateEntityUpdate("e3"),)},
        {
            "entity_updates": (
                CandidateEntityUpdate("e3", added_conditions=(momentary(),)),
            )
        },
        {"added_links": (CandidateLink("e3", "e2", RelationKind.LOCATED_IN),)},
        {
            "removed_links": (CandidateRemoval("l1"),),
            "added_links": (CandidateLink("e3", "e2", RelationKind.LOCATED_IN),),
        },
    ],
)
def test_an_item_the_same_proposal_uses_stays(areas) -> None:
    changes = approve(**areas)

    assert not retired(changes)
    assert (
        "deactivated_entities",
        DropCause.INVARIANT,
        InvariantCode.DEACTIVATION_IN_USE,
    ) in [(d.area, d.cause, d.code) for d in changes.dropped]


@pytest.mark.parametrize(
    "areas",
    [
        {},
        {"removed_links": (CandidateRemoval("l1"),)},
        {"entity_updates": (CandidateEntityUpdate("e4"),)},
        {"added_links": (CandidateLink("e4", "e2", RelationKind.LOCATED_IN),)},
    ],
)
def test_an_item_nothing_else_uses_is_retired(areas) -> None:
    assert retired(approve(**areas))


def test_a_link_of_a_redirected_duplicate_counts_for_the_existing_item() -> None:
    changes = approve(
        new_entities=(CandidateEntity("a", EntityKind.ITEM, "Lampe"),),
        added_links=(CandidateLink("a", "e2", RelationKind.LOCATED_IN),),
    )

    assert not retired(changes)


def test_a_redirect_alone_does_not_count() -> None:
    changes = approve(new_entities=(CandidateEntity("a", EntityKind.ITEM, "Lampe"),))

    assert retired(changes)
