"""A body part is no item of its own (TASK-102, rule 3)."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
)
from story_game.application.approve_world_changes import (
    ApprovedWorldChanges,
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import DropCause, ProposalOrigin
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    CreateEntity,
    EntityKind,
    InvariantCode,
    RelationKind,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

MAREN = sid("maren")
BRIN = sid("brin")
HANDLES = {"e1": MAREN, "e2": BRIN}


def world(*extra: WorldEntity) -> WorldState:
    actor = ActorProfile(ActorRole.NEUTRAL)
    return WorldState(
        entities=(
            WorldEntity(MAREN, EntityKind.CHARACTER, "Maren", actor=actor),
            WorldEntity(
                BRIN, EntityKind.CHARACTER, "Brin (Müller)", actor=actor,
                aliases=("der Müller",),
            ),
            *extra,
        )
    )


def approve(
    candidate: TurnChangeCandidate, current: WorldState | None = None
) -> ApprovedWorldChanges:
    numbers = count(1)
    current = current or world()
    changes = (
        ApproveWorldChanges(lambda: sid(f"new-{next(numbers)}"), FakeDiagnosticsLog())
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return changes


def created(changes: ApprovedWorldChanges) -> list[str]:
    return [
        item.operation.entity.label
        for item in changes.operations
        if isinstance(item.operation, CreateEntity)
    ]


def item(label: str, ref: str = "a", kind: EntityKind = EntityKind.ITEM) -> CandidateEntity:
    return CandidateEntity(ref, kind, label)


@pytest.mark.parametrize(
    "label",
    [
        "Hand",
        "linke Hand",
        "Linke Hand",
        "die linke Hand",
        "Hände",
        "blutige Füße",
        "Marens Hand",
        "Marens linke Hand",
        "Hand von Maren",
        "Auge der Maren",
        "Hand des Müllers",
        "Hand vom Müller",
        "Brins Kopf",
    ],
)
def test_a_new_item_that_is_only_a_body_part_is_dropped(label) -> None:
    changes = approve(TurnChangeCandidate(new_entities=(item(label),)))

    assert created(changes) == []
    assert [(d.area, d.cause, d.code) for d in changes.dropped] == [
        ("new_entities", DropCause.INVARIANT, InvariantCode.BODY_PART_ITEM)
    ]


@pytest.mark.parametrize(
    "label",
    [
        "Handschuh",
        "Tischbein",
        "Hand aus Stein",
        "Auge des Drachen",
        "Hand mit Ring",
        "Armbrust",
        "Jonas' Hand",
        "Glas Auge",
        "Schwert",
    ],
)
def test_anything_more_than_a_body_part_stays(label) -> None:
    changes = approve(TurnChangeCandidate(new_entities=(item(label),)))

    assert created(changes) == [label]


def test_the_name_of_a_creature_counts_also_in_the_genitive() -> None:
    dragon = WorldEntity(sid("drache"), EntityKind.CREATURE, "Drache")

    changes = approve(
        TurnChangeCandidate(new_entities=(item("Auge des Drachen"),)), world(dragon)
    )

    assert created(changes) == []


def test_the_name_of_a_new_character_counts() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                item("Jonas' Hand"),
                item("Jonas", "j", EntityKind.CHARACTER),
            )
        )
    )

    assert created(changes) == ["Jonas"]


def test_another_kind_is_not_checked() -> None:
    changes = approve(
        TurnChangeCandidate(new_entities=(item("Hand", kind=EntityKind.LOCATION),))
    )

    assert created(changes) == ["Hand"]


def test_what_depends_on_a_dropped_body_part_falls_with_it() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(item("Hand"), item("Hand", "b")),
            added_links=(
                CandidateLink("e1", "a", RelationKind.POSSESSES),
                CandidateLink("e1", "b", RelationKind.POSSESSES),
            ),
            added_facts=(CandidateFact("Sie zittert.", "a"),),
        )
    )

    assert changes.operations == ()
    assert {(d.area, d.index, d.cause) for d in changes.dropped} >= {
        ("added_links", 0, DropCause.DEPENDENCY),
        ("added_links", 1, DropCause.DEPENDENCY),
        ("added_facts", 0, DropCause.DEPENDENCY),
    }


def test_an_existing_item_of_that_name_still_takes_the_redirect() -> None:
    old = WorldEntity(sid("hand"), EntityKind.ITEM, "Hand")

    changes = approve(
        TurnChangeCandidate(
            new_entities=(item("Hand"),),
            added_facts=(CandidateFact("Sie ist kalt.", "a"),),
        ),
        world(old),
    )

    assert [d.cause for d in changes.dropped] == [DropCause.DUPLICATE_NAME]
    assert len(changes.operations) == 1


def test_the_game_start_drops_body_parts() -> None:
    result = ApproveInitialWorld().apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(
                entities=(
                    CandidateEntity("m", EntityKind.CHARACTER, "Maren"),
                    item("Marens Hand", "h"),
                )
            )
        )
    )

    assert [e.label for e in result.data.entities] == ["Maren"]
