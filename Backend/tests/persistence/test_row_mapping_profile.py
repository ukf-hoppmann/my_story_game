"""How the gender in a stored profile is read (no database)."""

from __future__ import annotations

import json

import pytest

from story_game.domain import CharacterProfile, Gender
from story_game.infrastructure.persistence.postgres.row_mapping import (
    _profile_from_row,
    _profile_values,
)


@pytest.mark.parametrize("gender", list(Gender))
def test_a_stored_gender_is_read_back(gender: Gender) -> None:
    profile = CharacterProfile(age="40", gender=gender)

    stored = json.loads(json.dumps(_profile_values(profile)))

    assert stored == {"age": "40", "gender": gender.value}
    assert _profile_from_row({"profile": stored}) == profile


@pytest.mark.parametrize(
    ("text", "gender"),
    [
        ("weiblich", Gender.FEMALE),
        ("Männlich", Gender.MALE),
        ("divers", Gender.DIVERSE),
        ("er", None),
        ("weiblich, wirkt jungenhaft", None),
        ("", None),
    ],
)
def test_free_text_of_an_older_game_counts_only_when_it_is_a_choice(
    text: str, gender: Gender | None
) -> None:
    read = _profile_from_row({"profile": {"age": "40", "gender": text}})

    assert read == CharacterProfile(age="40", gender=gender)


@pytest.mark.parametrize("settled", [True, False])
def test_a_settled_name_is_stored_only_when_set(settled: bool) -> None:
    profile = CharacterProfile(age="40", name_settled=settled)

    stored = json.loads(json.dumps(_profile_values(profile)))

    assert stored == {"age": "40"} | ({"name_settled": True} if settled else {})
    assert _profile_from_row({"profile": stored}) == profile
