"""A place is only removed together with a new one (TASK-102, rule 5, STORY-024)."""

from __future__ import annotations

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.domain import RelationKind
from tests.application.fixed_rules_world import BOOK, BRIN, HALL, WOLF, YARD, Approval


def approve(*removed: str, added=()) -> Approval:
    return Approval(
        TurnChangeCandidate(
            removed_links=tuple(CandidateRemoval(handle) for handle in removed),
            added_links=tuple(CandidateLink(*link) for link in added),
        )
    )


def place(approval: Approval, entity) -> object:
    return approval.state().location_of(entity)


def located(source: str, target: str):
    return (source, target, RelationKind.LOCATED_IN)


def test_a_figure_or_creature_keeps_its_place_without_a_new_one() -> None:
    approval = approve("l1", "l2")

    assert approval.dropped == [
        ("removed_links", 0, DropCause.LOCATION_WITHOUT_SUCCESSOR),
        ("removed_links", 1, DropCause.LOCATION_WITHOUT_SUCCESSOR),
    ]
    assert (place(approval, BRIN), place(approval, WOLF)) == (HALL, HALL)
    approval.assert_no_text_logged("Brin", "Halle")


def test_an_item_keeps_its_place_without_a_new_one() -> None:
    approval = approve("l3")

    assert approval.dropped == [
        ("removed_links", 0, DropCause.LOCATION_WITHOUT_SUCCESSOR)
    ]
    assert place(approval, BOOK) == HALL


def test_a_move_is_kept() -> None:
    approval = approve("l1", added=(located("e1", "e5"),))

    assert approval.dropped == []
    assert place(approval, BRIN) == YARD


def test_a_failing_new_place_keeps_the_old_one() -> None:
    approval = approve("l1", added=(located("e1", "e2"),))

    assert approval.dropped == [
        ("removed_links", 0, DropCause.PAIR),
        ("added_links", 0, DropCause.INVARIANT),
    ]
    assert place(approval, BRIN) == HALL


def test_two_new_places_keep_the_old_one() -> None:
    approval = approve("l1", added=(located("e1", "e5"), located("e1", "e4")))

    assert {(area, index) for area, index, _ in approval.dropped} == {
        ("removed_links", 0),
        ("added_links", 0),
        ("added_links", 1),
    }
    assert place(approval, BRIN) == HALL
