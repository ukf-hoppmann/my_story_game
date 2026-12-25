"""A new item that is no thing of its own is not stored."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateItemType,
    CandidateLink,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind, RelationKind
from tests.application.fixed_rules_world import BOOK, Approval

NO_THINGS = [item for item in CandidateItemType if item is not CandidateItemType.THING]


def item(label: str, item_type, ref: str = "n1", kind=EntityKind.ITEM, **more) -> CandidateEntity:
    return CandidateEntity(ref, kind, label, item_type=item_type, **more)


def labels(approval: Approval) -> set[str]:
    return {entity.label for entity in approval.state().active_entities}


@pytest.mark.parametrize("item_type", NO_THINGS)
def test_what_is_no_thing_of_its_own_is_dropped_with_its_dependents(item_type) -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(item("Bratenduft", item_type),),
            added_links=(CandidateLink("n1", "e4", RelationKind.LOCATED_IN),),
            added_facts=(CandidateFact("Er macht hungrig.", "n1"),),
        )
    )

    assert "Bratenduft" not in labels(approval)
    assert approval.dropped == [
        ("new_entities", 0, DropCause.NOT_A_THING),
        ("added_links", 0, DropCause.DEPENDENCY),
        ("added_facts", 0, DropCause.DEPENDENCY),
    ]
    approval.assert_no_text_logged("Bratenduft", "hungrig")


@pytest.mark.parametrize("item_type", [CandidateItemType.THING, None])
def test_a_thing_or_an_unanswered_question_is_stored(item_type) -> None:
    approval = Approval(TurnChangeCandidate(new_entities=(item("Laterne", item_type),)))

    assert "Laterne" in labels(approval)
    assert approval.dropped == []


@pytest.mark.parametrize("kind", [kind for kind in EntityKind if kind is not EntityKind.ITEM])
def test_the_answer_only_counts_for_items(kind) -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(item("Marktplatz", CandidateItemType.SCENERY, kind=kind),)
        )
    )

    assert "Marktplatz" in labels(approval)


@pytest.mark.parametrize(
    ("label", "same_as", "cause"),
    [
        ("Kassenbuch", None, DropCause.DUPLICATE_NAME),
        ("Buchdeckel", "e7", DropCause.SAME_AS),
    ],
)
def test_a_redirect_comes_first_and_keeps_the_links(label, same_as, cause) -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(item(label, CandidateItemType.PART, same_as=same_as),),
            added_links=(CandidateLink("e1", "n1", RelationKind.POSSESSES),),
        )
    )

    assert approval.dropped == [("new_entities", 0, cause)]
    assert any(
        link.kind is RelationKind.POSSESSES and link.target_id == BOOK
        for link in approval.state().active_links
    )


def test_an_unknown_same_as_does_not_save_it() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(item("Seiten", CandidateItemType.PART, same_as="e99"),)
        )
    )

    assert approval.dropped == [("new_entities", 0, DropCause.NOT_A_THING)]


def test_it_is_no_target_for_a_later_thing_of_the_same_name() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(
                item("Klinge", CandidateItemType.PART),
                item("Klinge", CandidateItemType.THING, "n2"),
            ),
            added_links=(CandidateLink("e2", "n2", RelationKind.POSSESSES),),
        )
    )

    assert "Klinge" in labels(approval)
    assert approval.dropped == [("new_entities", 0, DropCause.NOT_A_THING)]
