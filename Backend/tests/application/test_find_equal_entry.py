"""What still holds is not stored a second time (TASK-102, rule 6)."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.domain import (
    AddFact,
    AddLink,
    DeactivateFact,
    FactLifetime,
    RelationKind,
)
from tests.application.fixed_rules_world import HALL, Approval
from tests.ids import sid


def facts(*facts, **more) -> Approval:
    return Approval(TurnChangeCandidate(added_facts=facts, **more))


def links(*added, removed=()) -> Approval:
    return Approval(
        TurnChangeCandidate(
            added_links=tuple(CandidateLink(*a[:3], description=a[3] if a[3:] else "") for a in added),
            removed_links=tuple(CandidateRemoval(h) for h in removed),
        )
    )


def expired_facts(approval: Approval) -> list:
    return [op for op in approval.changes.expired if isinstance(op, DeactivateFact)]


def added(approval: Approval, kind) -> int:
    return sum(isinstance(o.operation, kind) for o in approval.changes.operations)


DUPLICATE_FACT = [("added_facts", 0, DropCause.DUPLICATE)]


def test_a_fact_that_still_holds_is_dropped_ignoring_case_and_punctuation() -> None:
    approval = facts(CandidateFact("brin FÜHRT das Gasthaus", subject_ref="e1"))

    assert approval.dropped == DUPLICATE_FACT
    approval.assert_no_text_logged("Gasthaus", "brin")


@pytest.mark.parametrize(
    "fact",
    [
        CandidateFact("Brin führt das Gasthaus.", subject_ref="e2"),
        CandidateFact("Brin führt das alte Gasthaus.", subject_ref="e1"),
    ],
)
def test_another_subject_or_text_is_kept(fact) -> None:
    approval = facts(fact)

    assert approval.dropped == []
    assert added(approval, AddFact) == 1


@pytest.mark.parametrize(
    "fact",
    [
        CandidateFact("Brin führt das Gasthaus."),
        CandidateFact(
            "Im Kamin brennt ein Feuer.",
            subject_ref="e4",
            lifetime=CandidateLifetime.SCENE,
        ),
    ],
)
def test_a_missing_subject_on_one_side_is_no_difference(fact) -> None:
    assert facts(fact).dropped == DUPLICATE_FACT


def test_the_text_is_compared_after_the_handles() -> None:
    approval = facts(CandidateFact("e1 führt das Gasthaus.", subject_ref="e1"))

    assert approval.dropped == DUPLICATE_FACT


def test_a_fact_removed_and_added_again_is_added() -> None:
    approval = facts(
        CandidateFact("Brin führt das Gasthaus.", subject_ref="e1"),
        removed_facts=(CandidateRemoval("f2"),),
    )

    assert approval.dropped == []
    assert added(approval, AddFact) == 1


def test_two_equal_facts_of_one_proposal_are_stored_once() -> None:
    approval = facts(
        CandidateFact("Es regnet."), CandidateFact("es regnet!")
    )

    assert approval.dropped == [("added_facts", 1, DropCause.DUPLICATE)]
    assert added(approval, AddFact) == 1


FIRE = "Im Kamin brennt ein Feuer."


def test_a_restated_scene_fact_survives_the_change_of_scene() -> None:
    approval = facts(
        CandidateFact(FIRE, lifetime=CandidateLifetime.SCENE),
        scene=(CandidateSceneReference("e5"),),
    )

    assert approval.dropped == DUPLICATE_FACT
    assert expired_facts(approval) == []
    assert any(f.id == sid("f-fire") for f in approval.state().active_facts)


def test_a_scene_fact_can_become_permanent() -> None:
    approval = facts(
        CandidateFact(FIRE), scene=(CandidateSceneReference("e5"),)
    )

    assert approval.dropped == []
    assert [op.fact_id for op in expired_facts(approval)] == [sid("f-fire")]
    assert [
        f.lifetime for f in approval.state().active_facts if f.statement == FIRE
    ] == [FactLifetime.PERMANENT]


def test_the_permanent_one_of_two_equal_facts_is_the_restated_one() -> None:
    approval = facts(
        CandidateFact(FIRE),
        CandidateFact(FIRE, lifetime=CandidateLifetime.SCENE),
        scene=(CandidateSceneReference("e5"),),
    )

    assert approval.dropped == [("added_facts", 1, DropCause.DUPLICATE)]
    assert [op.fact_id for op in expired_facts(approval)] == [sid("f-fire")]


def test_a_permanent_fact_is_not_repeated_for_the_scene() -> None:
    approval = facts(
        CandidateFact(
            "Brin führt das Gasthaus.", subject_ref="e1", lifetime=CandidateLifetime.SCENE
        )
    )

    assert approval.dropped == DUPLICATE_FACT


def test_another_scene_fact_does_not_keep_the_old_one() -> None:
    approval = facts(
        CandidateFact("Draußen regnet es.", lifetime=CandidateLifetime.SCENE),
        scene=(CandidateSceneReference("e5"),),
    )

    assert [op.fact_id for op in expired_facts(approval)] == [sid("f-fire")]
    assert [f.lifetime for f in approval.state().active_facts if f.statement.startswith("Draußen")] == [
        FactLifetime.SCENE
    ]


DUPLICATE_LINK = [("added_links", 0, DropCause.DUPLICATE)]


@pytest.mark.parametrize(
    "link",
    [
        ("e1", "e2", RelationKind.KNOWS),
        ("e2", "e1", RelationKind.RELATED_TO, "vetter!"),
        ("e1", "e4", RelationKind.LOCATED_IN),
    ],
)
def test_a_link_that_still_holds_is_dropped(link) -> None:
    approval = links(link)

    assert approval.dropped == DUPLICATE_LINK
    assert approval.state().location_of(sid("brin")) == HALL


@pytest.mark.parametrize(
    "link",
    [
        ("e2", "e1", RelationKind.KNOWS),
        ("e2", "e1", RelationKind.RELATED_TO, "Gläubiger"),
        ("e1", "e3", RelationKind.RELATED_TO),
    ],
)
def test_other_ends_or_another_description_are_kept(link) -> None:
    approval = links(link)

    assert approval.dropped == []
    assert added(approval, AddLink) == 1


def test_two_equal_links_of_one_proposal_are_stored_once() -> None:
    approval = links(("e1", "e3", RelationKind.RELATED_TO), ("e1", "e3", RelationKind.RELATED_TO))

    assert approval.dropped == [("added_links", 1, DropCause.DUPLICATE)]


def test_a_link_removed_and_added_again_is_added() -> None:
    approval = links(("e1", "e4", RelationKind.LOCATED_IN), removed=("l1",))

    assert approval.dropped == []
    assert added(approval, AddLink) == 1
