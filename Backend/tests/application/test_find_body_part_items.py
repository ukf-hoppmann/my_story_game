"""A body part or gesture of a character is no item (TASK-102, rule 2)."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.find_body_part_items import (
    FindBodyPartItems,
    FindBodyPartItemsRequest,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLink,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind, RelationKind
from tests.application.fixed_rules_world import Approval, world


def found(label: str, kind: EntityKind = EntityKind.ITEM, more=()) -> bool:
    candidate = TurnChangeCandidate(
        new_entities=(CandidateEntity("n1", kind, label), *more)
    )
    result = FindBodyPartItems().apply(FindBodyPartItemsRequest(world(), candidate)).data
    return 0 in result


@pytest.mark.parametrize(
    "label",
    [
        "Brins linke Hand",
        "Brins Schulter",
        "Hans' Blick",
        "die Wirtins Lächeln",
        "Seine Hand",
        "ihr kurzer, fester Griff",
        "Brin's left hand",
        "Brin’s smile",
        "her voice",
        "Brins Unterarm",
        "Brins Zunge",
        "Hand von Brin",
        "linke Hand von Brin",
        "Der Blick der Wirtin",
        "Stirn des Hans",
        "left hand of Brin",
    ],
)
def test_a_body_part_or_gesture_of_a_character_is_one(label) -> None:
    assert found(label)


@pytest.mark.parametrize(
    "label",
    [
        "Fingerspitzen-Berührung",
        "Hand\u2011Berührung",
        "die Hand-Geste",
        "Brins Schulter-Berührung",
        "Hans' leichter Hand-Griff",
        "Hand-Berührung von Brin",
    ],
)
def test_a_compound_of_listed_words_is_one(label) -> None:
    assert found(label)


@pytest.mark.parametrize("label", ["Hand-Spiegel", "Brins Hand-Spiegel", "Kopf-", "Hand-Berührung-Stein"])
def test_a_compound_with_another_word_stays(label) -> None:
    assert not found(label)


@pytest.mark.parametrize(
    "label",
    ["linke Hand", "Rechter Unterarm", "die Hand", "Hand", "rechter Fuß", "beide Augen", "left hand"],
)
def test_a_plain_body_part_needs_no_name(label) -> None:
    assert found(label)


@pytest.mark.parametrize(
    "label",
    [
        "abgetrennte Hand",
        "Goldener Zahn",
        "Zahn",
        "eiserne Faust",
        "Haut",
        "Griff",
        "Stimme",
        "linker Griff",
        "Hand aus Stein",
        "Tischbein",
        "chest",
        "Brin's chest",
        "Körper",
    ],
)
def test_what_can_be_a_find_or_a_thing_is_kept(label) -> None:
    assert not found(label)


@pytest.mark.parametrize(
    "label",
    [
        "Brins Buch",
        "Brins Handschuh",
        "Auge des Drachen",
        "Hand von Halle",
        "Hand des Grauwolfs",
        "Buch von Brin",
        "Brins sehr alte linke Hand",
        "Brins Alte Hand",
        "Brins Hand aus Messing",
        "Halles Arm",
        "Brinhilds Hand",
        "Grauwolfs Stimme",
    ],
)
def test_other_names_are_kept(label) -> None:
    assert not found(label)


def test_only_items_are_meant() -> None:
    assert not found("Brins Hand", EntityKind.LOCATION)


def test_a_new_character_counts_too() -> None:
    sela = CandidateEntity("n2", EntityKind.CHARACTER, "Sela (Magd)")

    assert found("Selas Hand", more=(sela,))


def test_the_dependents_fall_with_it() -> None:
    approval = Approval(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("n1", EntityKind.ITEM, "Brins linke Hand"),
                CandidateEntity("n2", EntityKind.ITEM, "Brins Handschuh"),
            ),
            added_links=(CandidateLink("e1", "n1", RelationKind.POSSESSES),),
            added_facts=(CandidateFact("Die Hand zittert.", subject_ref="n1"),),
        )
    )

    assert approval.dropped == [
        ("new_entities", 0, DropCause.BODY_PART),
        ("added_links", 0, DropCause.DEPENDENCY),
        ("added_facts", 0, DropCause.DEPENDENCY),
    ]
    assert [e.label for e in approval.state().entities][-1] == "Brins Handschuh"
    approval.assert_no_text_logged("Hand", "Brin")
