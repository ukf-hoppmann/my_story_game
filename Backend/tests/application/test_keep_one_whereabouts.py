"""Of several whereabouts one counts, and it replaces the old one (STORY-024)."""

from __future__ import annotations

from story_game.application.diagnostics import DropCause
from story_game.application.llm import CandidateEntity
from story_game.domain import EntityKind, RemoveLink
from tests.application.whereabouts_world import (
    Run,
    contains,
    located,
    new_item,
    possesses,
    proposal,
)
from tests.ids import sid

GONE = DropCause.SUPERSEDED


def test_of_several_owners_the_last_counts() -> None:
    run = Run(proposal(added=(possesses("e2", "e6"), possesses("e3", "e6"))))

    assert run.dropped == [("added_links", 0, GONE)]
    assert run.whereabouts("Becher") == [("possesses", "Händlerin")]


def test_of_several_places_the_last_counts() -> None:
    run = Run(proposal(added=(located("e8", "e4"), located("e8", "e5"))))

    assert run.dropped == [("added_links", 0, GONE)]
    assert run.whereabouts("Truhe") == [("located_in", "Die Gilde")]


def test_an_owner_outweighs_a_place_and_a_container() -> None:
    run = Run(
        proposal(
            added=(possesses("e2", "e6"), located("e6", "e5"), contains("e8", "e6"))
        )
    )

    assert run.dropped == [("added_links", 1, GONE), ("added_links", 2, GONE)]
    assert run.whereabouts("Becher") == [("possesses", "Wirt")]


def test_a_new_owner_replaces_the_old_one_without_a_removal() -> None:
    run = Run(proposal(added=(possesses("e2", "e6"),)))

    assert run.dropped == []
    assert run.whereabouts("Becher") == [("possesses", "Wirt")]


def test_a_new_owner_replaces_a_container_that_has_no_handle() -> None:
    run = Run(proposal(added=(possesses("e2", "e9"),)), link_handles={})

    assert run.whereabouts("Münze") == [("possesses", "Wirt")]
    assert [
        o.operation.link_id
        for o in run.changes.operations
        if isinstance(o.operation, RemoveLink)
    ] == [sid("l-chest-coin")]


def test_a_new_place_replaces_the_old_place_without_a_removal() -> None:
    run = Run(proposal(added=(located("e8", "e5"),)), link_handles={})

    assert run.dropped == []
    assert run.whereabouts("Truhe") == [("located_in", "Die Gilde")]


def test_a_new_place_does_not_take_an_item_from_its_owner() -> None:
    run = Run(proposal(added=(located("e6", "e4"),)))

    assert run.dropped == [("added_links", 0, GONE)]
    assert run.whereabouts("Becher") == [("possesses", "Jorin")]


def test_a_new_place_ends_an_ownership_the_proposal_removes() -> None:
    run = Run(proposal(removed=("l2",), added=(located("e6", "e4"),)))

    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]


def test_naming_the_present_owner_again_changes_nothing() -> None:
    run = Run(proposal(added=(possesses("e1", "e6"),)))

    assert run.dropped == [("added_links", 0, DropCause.DUPLICATE)]
    assert run.changes.operations == ()


def test_an_unusable_owner_does_not_take_part() -> None:
    run = Run(
        proposal(removed=("l2",), added=(possesses("e2", "e6"), possesses("e4", "e6")))
    )

    assert run.whereabouts("Becher") == [("possesses", "Wirt")]


def test_a_new_item_has_the_last_of_its_owners() -> None:
    run = Run(
        proposal(
            new_entities=(new_item("n1", "Liste"),),
            added=(possesses("e2", "n1"), possesses("e3", "n1")),
        )
    )

    assert run.whereabouts("Liste") == [("possesses", "Händlerin")]


def test_a_new_character_can_be_the_owner() -> None:
    run = Run(
        proposal(
            new_entities=(CandidateEntity("n1", EntityKind.CHARACTER, "Sela"),),
            added=(possesses("n1", "e6"),),
        )
    )

    assert run.whereabouts("Becher") == [("possesses", "Sela")]
