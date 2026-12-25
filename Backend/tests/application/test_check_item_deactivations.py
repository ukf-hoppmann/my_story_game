"""An item the same proposal still uses stays active (TASK-102, rules 3 and 4)."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.domain import (
    CreateEntity,
    DeactivateEntity,
    EntityKind,
    InvariantCode,
    RelationKind,
)
from tests.application.fixed_rules_world import BOOK, FLASK, Approval

EMPTY = CandidateEntityUpdate("e6", new_conditions=(CandidateCondition("leer"),))


def deactivate(handle: str = "e6", **more) -> Approval:
    return Approval(
        TurnChangeCandidate(deactivated_entities=(CandidateRemoval(handle),), **more)
    )


def inactive(approval: Approval) -> list:
    return [e.id for e in approval.state().entities if e.inactive_at is not None]


@pytest.mark.parametrize(
    "more",
    [
        {"entity_updates": (EMPTY,)},
        {"added_links": (CandidateLink("e1", "e6", RelationKind.POSSESSES),)},
        {"added_links": (CandidateLink("e6", "e5", RelationKind.LOCATED_IN),)},
    ],
)
def test_an_item_the_proposal_updates_or_links_stays_active(more) -> None:
    approval = deactivate(**more)

    assert approval.dropped == [("deactivated_entities", 0, DropCause.STILL_IN_USE)]
    assert inactive(approval) == []
    approval.assert_no_text_logged("Trinkflasche", "leer")


def test_naming_another_thing_does_not_keep_an_item() -> None:
    approval = deactivate(
        entity_updates=(CandidateEntityUpdate("e7", new_conditions=(CandidateCondition("nass"),)),),
        added_facts=(CandidateFact("Die Flasche ist zerbrochen.", subject_ref="e6"),),
    )

    assert approval.dropped == []
    assert inactive(approval) == [FLASK]


def test_what_is_no_item_keeps_its_own_reason() -> None:
    approval = deactivate("e1", entity_updates=(CandidateEntityUpdate("e1"),))

    assert approval.changes.dropped[0].code is InvariantCode.DEACTIVATE_NOT_ALLOWED


# ---------------------------------------------- consumed and new (rule 4)


def new_flask(same_as: str | None = None, label: str = "Trinkflasche"):
    return CandidateEntity("n1", EntityKind.ITEM, label, same_as=same_as)


@pytest.mark.parametrize("item", [new_flask(), new_flask("e6", "Feldflasche")])
def test_a_consumed_item_does_not_count_as_existing(item) -> None:
    approval = deactivate(
        new_entities=(item,),
        added_links=(CandidateLink("e1", "n1", RelationKind.POSSESSES),),
    )

    assert approval.dropped == []
    assert inactive(approval) == [FLASK]
    (created,) = [
        o.operation.entity
        for o in approval.changes.operations
        if isinstance(o.operation, CreateEntity)
    ]
    assert created.label == item.label and created.id != FLASK


@pytest.mark.parametrize("item", [new_flask(), new_flask("e6", "Feldflasche")])
def test_an_item_still_in_use_counts_as_existing(item) -> None:
    approval = deactivate(new_entities=(item,), entity_updates=(EMPTY,))

    cause = DropCause.SAME_AS if item.same_as else DropCause.DUPLICATE_NAME
    assert approval.dropped == [
        ("new_entities", 0, cause),
        ("deactivated_entities", 0, DropCause.STILL_IN_USE),
    ]


def test_another_item_of_the_proposal_still_redirects_to_the_new_one() -> None:
    approval = deactivate(
        new_entities=(new_flask(), CandidateEntity("n2", EntityKind.ITEM, "Trinkflasche")),
    )

    assert approval.dropped == [("new_entities", 1, DropCause.DUPLICATE_NAME)]


def test_without_a_turn_number_the_item_stays_and_counts() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(new_flask(),),
            deactivated_entities=(CandidateRemoval("e6"),),
        ),
        sequence=None,
    )

    assert approval.dropped == [
        ("new_entities", 0, DropCause.DUPLICATE_NAME),
        ("deactivated_entities", 0, DropCause.INVARIANT),
    ]
    assert not [
        o for o in approval.changes.operations if isinstance(o.operation, DeactivateEntity)
    ]


def test_an_unused_book_is_no_matter_of_the_flask() -> None:
    approval = deactivate("e7", new_entities=(new_flask(),))

    assert approval.dropped == [("new_entities", 0, DropCause.DUPLICATE_NAME)]
    assert inactive(approval) == [BOOK]
