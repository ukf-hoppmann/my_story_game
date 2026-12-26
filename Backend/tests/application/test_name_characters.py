"""Which name of a proposal an existing character gets."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import CleanCause
from story_game.application.llm import CandidateEntityUpdate, TurnChangeCandidate
from story_game.application.world_approval.name_characters import (
    NameCharacters,
    NameCharactersRequest,
    NamedCharacters,
)
from story_game.domain import (
    CharacterProfile,
    EntityKind,
    WorldEntity,
    WorldState,
)
from tests.ids import sid

STRANGER = WorldEntity(
    sid("stranger"), EntityKind.CHARACTER, "hagere Frau", aliases=("Botin",)
)
ODO = WorldEntity(sid("odo"), EntityKind.CHARACTER, "Odo (Fährmann)", aliases=("der Alte",))
SETTLED = WorldEntity(
    sid("tilda"),
    EntityKind.CHARACTER,
    "Tilda",
    profile=CharacterProfile(name_settled=True),
)
DOG = WorldEntity(sid("dog"), EntityKind.CREATURE, "grauer Hund")
INN = WorldEntity(sid("inn"), EntityKind.LOCATION, "Schenke")
HANDLES = {
    "e1": STRANGER.id,
    "e2": ODO.id,
    "e3": SETTLED.id,
    "e4": DOG.id,
    "e5": INN.id,
}


def name(*names: tuple[str, str], aliases: tuple[str, ...] | None = None) -> NamedCharacters:
    return (
        NameCharacters()
        .apply(
            NameCharactersRequest(
                WorldState(entities=(STRANGER, ODO, SETTLED, DOG, INN)),
                TurnChangeCandidate(
                    entity_updates=tuple(
                        CandidateEntityUpdate(handle, aliases=aliases, new_name=text)
                        for handle, text in names
                    )
                ),
                HANDLES,
            )
        )
        .data
    )


def refused(result: NamedCharacters) -> list[tuple]:
    return [(item.key, item.cause, item.removed) for item in result.cleaned]


def test_the_first_proper_name_becomes_the_label() -> None:
    result = name(("e1", " Marte  Vell "))

    assert result.labels == {STRANGER.id: "Marte Vell"}
    assert refused(result) == []


@pytest.mark.parametrize("text", ["", "Botin", "botin", "Hagere Frau"])
def test_a_name_the_character_already_has_changes_nothing(text: str) -> None:
    result = name(("e1", text))

    assert (dict(result.labels), refused(result)) == ({}, [])
    assert result.candidate.entity_updates[0].aliases is None


@pytest.mark.parametrize(
    ("handle", "text"),
    [("e3", "Tilly"), ("e4", "Fenn")],
    ids=["its name is settled", "a creature"],
)
def test_a_name_that_cannot_be_the_label_becomes_an_alias(handle: str, text: str) -> None:
    result = name((handle, text), aliases=("Kleine",))

    assert dict(result.labels) == {}
    assert result.candidate.entity_updates[0].aliases == ("Kleine", text)
    assert refused(result) == []


def test_the_second_name_of_a_turn_becomes_an_alias() -> None:
    result = name(("e1", "Marte"), ("e1", "Marte"), ("e1", "Vell"))

    assert result.labels == {STRANGER.id: "Marte"}
    assert [item.aliases for item in result.candidate.entity_updates] == [
        None,
        None,
        ("Vell",),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "Sie",
        "Ich",
        "unbekannt",
        "Unbekannt",
        "Name nicht genannt",
        "NPC",
        "Spielerfigur",
        "Die Botin aus dem Tal",
        "Eine Frau",
        "The Messenger",
        "stille Botin",
        "…",
        "M" * 101,
    ],
)
def test_what_is_no_proper_name_is_refused(text: str) -> None:
    result = name(("e1", text))

    assert dict(result.labels) == {}
    assert result.candidate.entity_updates[0].aliases is None
    assert refused(result) == [(("entity_updates", 0), CleanCause.UNUSABLE_NAME, (text,))]


@pytest.mark.parametrize("text", ["Odo", "odo (Fährmann)", "Tilda", "Grauer Hund"])
def test_the_name_of_someone_else_is_refused(text: str) -> None:
    result = name(("e1", text))

    assert dict(result.labels) == {}
    assert [cause for _, cause, _ in refused(result)] == [CleanCause.UNUSABLE_NAME]


def test_one_name_for_two_characters_is_refused_for_both() -> None:
    result = name(("e1", "Marte"), ("e2", "Marte"))

    assert dict(result.labels) == {}
    assert [key for key, _, _ in refused(result)] == [
        ("entity_updates", 0),
        ("entity_updates", 1),
    ]


@pytest.mark.parametrize("handle", ["e5", "e99"])
def test_only_a_being_has_a_name(handle: str) -> None:
    result = name((handle, "Marte"))

    assert dict(result.labels) == {}
    assert [cause for _, cause, _ in refused(result)] == [CleanCause.UNUSABLE_NAME]
