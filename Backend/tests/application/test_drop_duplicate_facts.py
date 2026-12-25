"""A turn adds no fact the world already holds (TASK-102, rule 1)."""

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
from story_game.application.diagnostics import (
    DropCause,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLifetime,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    EntityKind,
    Fact,
    FactLifetime,
    InvariantCode,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

BRIN = sid("brin")
OTTA = sid("otta")
MILL = sid("mill")
YARD = sid("yard")
FACT = sid("fact")
HANDLES = {"e1": BRIN, "e2": OTTA, "e3": MILL, "e4": YARD}
FACT_HANDLES = {"f1": FACT}
TEXT = "Das Mehl ist nass."


def fact(subject=BRIN, lifetime=FactLifetime.PERMANENT, inactive=None) -> Fact:
    return Fact(
        id=FACT, statement=TEXT, subject_id=subject, lifetime=lifetime, inactive_at=inactive
    )


def world(*facts: Fact) -> WorldState:
    actor = ActorProfile(ActorRole.NEUTRAL)
    return WorldState(
        entities=(
            WorldEntity(BRIN, EntityKind.CHARACTER, "Brin", actor=actor),
            WorldEntity(OTTA, EntityKind.CHARACTER, "Otta", actor=actor),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
            WorldEntity(YARD, EntityKind.LOCATION, "Hof"),
        ),
        facts=facts,
        scene_location_ids=(MILL,),
    )


def new_fact(
    statement: str = TEXT, subject: str | None = "e1", lifetime=CandidateLifetime.PERMANENT
) -> CandidateFact:
    return CandidateFact(statement, subject, lifetime=lifetime)


def approve(
    candidate: TurnChangeCandidate,
    current: WorldState,
    diagnostics: FakeDiagnosticsLog | None = None,
) -> ApprovedWorldChanges:
    numbers = count(1)
    changes = (
        ApproveWorldChanges(
            lambda: sid(f"new-{next(numbers)}"), diagnostics or FakeDiagnosticsLog()
        )
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                fact_handles=FACT_HANDLES,
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    for operation in changes.expired:
        current = current.apply_operation(operation)
    return changes


def added(changes: ApprovedWorldChanges) -> list[str]:
    return [
        item.operation.fact.statement
        for item in changes.operations
        if isinstance(item.operation, AddFact)
    ]


def dropped(changes: ApprovedWorldChanges) -> list[tuple[str, int, InvariantCode]]:
    return [(item.area, item.index, item.code) for item in changes.dropped]


@pytest.mark.parametrize(
    "item",
    [
        new_fact(),
        new_fact("  das  mehl ist NASS !"),
        new_fact("Das Mehl ist nass"),
        new_fact(subject=None),
        new_fact(lifetime=CandidateLifetime.SCENE),
    ],
)
def test_a_fact_that_repeats_an_active_one_is_dropped(item) -> None:
    changes = approve(TurnChangeCandidate(added_facts=(item,)), world(fact()))

    assert added(changes) == []
    assert dropped(changes) == [("added_facts", 0, InvariantCode.DUPLICATE_FACT)]


def test_an_existing_fact_without_a_subject_matches_any_subject() -> None:
    changes = approve(
        TurnChangeCandidate(added_facts=(new_fact(),)), world(fact(subject=None))
    )

    assert added(changes) == []


@pytest.mark.parametrize(
    ("item", "current"),
    [
        (new_fact(subject="e2"), world(fact())),
        (new_fact("Das Mehl ist trocken."), world(fact())),
        (new_fact(), world(fact(inactive=StorySequence(1)))),
        (new_fact(), world(fact(lifetime=FactLifetime.SCENE))),
    ],
)
def test_another_subject_or_statement_or_a_passing_fact_is_no_duplicate(item, current) -> None:
    changes = approve(TurnChangeCandidate(added_facts=(item,)), current)

    assert added(changes) == [item.statement]
    assert changes.dropped == ()


def test_a_scene_fact_blocks_another_scene_fact() -> None:
    changes = approve(
        TurnChangeCandidate(added_facts=(new_fact(lifetime=CandidateLifetime.SCENE),)),
        world(fact(lifetime=FactLifetime.SCENE)),
    )

    assert added(changes) == []


def test_a_fact_removed_in_the_same_turn_does_not_count() -> None:
    changes = approve(
        TurnChangeCandidate(
            removed_facts=(CandidateRemoval("f1"),), added_facts=(new_fact(),)
        ),
        world(fact()),
    )

    assert added(changes) == [TEXT]


def test_a_scene_fact_that_expires_with_the_new_scene_does_not_count() -> None:
    changes = approve(
        TurnChangeCandidate(
            added_facts=(new_fact(lifetime=CandidateLifetime.SCENE),),
            scene=(CandidateSceneReference("e4"),),
        ),
        world(fact(lifetime=FactLifetime.SCENE)),
    )

    assert added(changes) == [TEXT]
    assert len(changes.expired) == 1


def test_a_later_new_fact_repeating_an_earlier_new_one_is_dropped() -> None:
    changes = approve(
        TurnChangeCandidate(added_facts=(new_fact(), new_fact(subject=None))), world()
    )

    assert added(changes) == [TEXT]
    assert dropped(changes) == [("added_facts", 1, InvariantCode.DUPLICATE_FACT)]


def test_a_dropped_earlier_fact_does_not_block_the_later_one() -> None:
    changes = approve(
        TurnChangeCandidate(
            added_facts=(
                new_fact(lifetime=CandidateLifetime.MOMENTARY),
                new_fact(subject="e9"),
                new_fact(),
            )
        ),
        world(),
    )

    assert added(changes) == [TEXT]
    assert [item[1] for item in dropped(changes)] == [0, 1]


def test_a_fact_dropped_as_a_duplicate_does_not_block_a_later_one() -> None:
    # The second repeats the existing one; the third differs from it in subject.
    changes = approve(
        TurnChangeCandidate(
            added_facts=(new_fact(subject=None), new_fact(subject="e2"))
        ),
        world(fact()),
    )

    assert added(changes) == [TEXT]
    assert dropped(changes) == [("added_facts", 0, InvariantCode.DUPLICATE_FACT)]


def test_the_subject_counts_after_a_redirect() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("a", EntityKind.CHARACTER, "Brin"),),
            added_facts=(new_fact(subject="a"),),
        ),
        world(fact()),
    )

    assert added(changes) == []


def test_the_drop_is_reported_without_model_text() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(added_facts=(new_fact(),)), world(fact()), diagnostics
    )

    events = [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]
    assert [(e.area, e.cause, e.code) for e in events] == [
        ("added_facts", DropCause.INVARIANT, InvariantCode.DUPLICATE_FACT)
    ]
    assert "Mehl" not in str(events[0].log_fields())


def test_the_game_start_drops_a_repeated_fact() -> None:
    result = ApproveInitialWorld().apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(
                facts=(CandidateFact(TEXT), CandidateFact("das mehl ist nass"))
            )
        )
    )

    assert [item.statement for item in result.data.facts] == [TEXT]
