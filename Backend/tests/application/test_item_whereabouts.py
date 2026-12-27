"""Every item stays with somebody or somewhere (STORY-024)."""

from __future__ import annotations

from story_game.application.diagnostics import DropCause
from tests.application.whereabouts_world import (
    Run,
    contains,
    located,
    possesses,
    proposal,
)

WITH_JORIN = [("possesses", "Jorin")]
KEPT = DropCause.LOCATION_WITHOUT_SUCCESSOR


# ---------------------------------------------- the old one stays (point 1)


def test_an_owner_is_kept_without_a_new_whereabouts() -> None:
    run = Run(proposal(removed=("l2",)))

    assert run.dropped == [("removed_links", 0, KEPT)]
    assert run.whereabouts("Becher") == WITH_JORIN


def test_an_owner_is_kept_when_the_new_place_is_unknown() -> None:
    run = Run(proposal(removed=("l2",), added=(located("e6", "nirgends"),)))

    assert ("removed_links", 0, KEPT) in run.dropped
    assert run.whereabouts("Becher") == WITH_JORIN


def test_a_place_and_a_container_are_kept_without_a_new_one() -> None:
    run = Run(proposal(removed=("l4", "l5")))

    assert run.dropped == [("removed_links", 0, KEPT), ("removed_links", 1, KEPT)]
    assert run.whereabouts("Truhe") == [("located_in", "Die Schenke")]
    assert run.whereabouts("Münze") == [("contains", "Truhe")]


def test_a_usable_new_place_takes_the_item_from_its_owner() -> None:
    run = Run(proposal(removed=("l2",), added=(located("e6", "e4"),)))

    assert run.dropped == []
    assert run.whereabouts("Becher") == [("located_in", "Die Schenke")]


def test_something_taken_out_of_a_container_is_one_move() -> None:
    run = Run(proposal(removed=("l5",), added=(possesses("e1", "e9"),)))

    assert run.dropped == []
    assert run.whereabouts("Münze") == WITH_JORIN


def test_an_unusable_new_container_keeps_the_owner() -> None:
    run = Run(proposal(removed=("l2",), added=(contains("nirgends", "e6"),)))

    assert run.whereabouts("Becher") == WITH_JORIN


def test_a_container_is_no_new_place_for_a_being() -> None:
    run = Run(proposal(removed=("l1",), added=(contains("e8", "e1"),)))

    assert ("removed_links", 0, KEPT) in run.dropped
    assert run.after.location_of(run.named("Jorin").id) == run.named("Die Schenke").id
