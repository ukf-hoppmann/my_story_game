"""Which proposed texts end up in the profile of a character (no model)."""

from __future__ import annotations

import pytest

from story_game.application.world_approval.fill_character_profile import (
    FillCharacterProfile,
    FillCharacterProfileRequest,
    FilledProfile,
)
from story_game.application.llm import CandidateProfile
from story_game.domain import (
    PROFILE_FIELD_MAX_LENGTH,
    PROFILE_FIELDS,
    CharacterProfile,
    Gender,
)


def fill(proposed: CandidateProfile, current=CharacterProfile()) -> FilledProfile:
    return FillCharacterProfile().apply(
        FillCharacterProfileRequest(current, proposed)
    ).data


def test_the_candidate_has_exactly_the_fields_of_the_domain() -> None:
    assert tuple(CandidateProfile.__dataclass_fields__) == PROFILE_FIELDS


def test_empty_fields_are_filled_and_filled_ones_stay() -> None:
    current = CharacterProfile(age="Mitte 30", edited_by_user=True)

    result = fill(CandidateProfile(age="um die 50", gender=Gender.FEMALE), current)

    assert result.profile == CharacterProfile(
        age="Mitte 30", gender=Gender.FEMALE, edited_by_user=True
    )
    assert result.already_filled == ("um die 50",)
    assert result.unusable == ()


def test_repeating_what_is_there_is_nothing_to_report() -> None:
    result = fill(CandidateProfile(age="mitte 30."), CharacterProfile(age="Mitte 30"))

    assert (result.already_filled, result.unusable) == ((), ())


@pytest.mark.parametrize(
    "text",
    [
        "unbekannt",
        "Unbekannt.",
        "nicht bekannt",
        "Alter nicht genannt",
        "wird nicht genannt",
        "ist unbekannt",
        "nicht erwähnt (nur der Name)",
        "keine Angabe",
        "Keine",
        "unklar",
        "null",
        "None",
        "n/a",
        "-",
        "?",
        "unknown",
    ],
)
def test_a_placeholder_leaves_the_field_empty(text: str) -> None:
    result = fill(CandidateProfile(age=text, traits="stur"))

    assert result.profile == CharacterProfile(traits="stur")
    assert result.unusable == (text,)


@pytest.mark.parametrize(
    "text",
    ["Vater unbekannt", "unbekannter Herkunft, aus dem Norden", "keine Angst vor Wasser", "7"],
)
def test_a_text_that_says_something_is_kept(text: str) -> None:
    assert fill(CandidateProfile(background=text)).profile.background == text


def test_a_text_that_is_too_long_is_not_stored() -> None:
    long = "x" * (PROFILE_FIELD_MAX_LENGTH + 1)

    result = fill(CandidateProfile(appearance=long))

    assert result.profile == CharacterProfile()
    assert result.unusable == (long,)


def test_a_filled_gender_stays_and_the_other_one_is_reported() -> None:
    result = fill(CandidateProfile(gender=Gender.MALE), CharacterProfile(gender=Gender.FEMALE))

    assert result.profile.gender is Gender.FEMALE
    assert result.already_filled == ("männlich",)
    assert fill(
        CandidateProfile(gender=Gender.MALE), CharacterProfile(gender=Gender.MALE)
    ).already_filled == ()


@pytest.mark.parametrize(
    "text",
    ["player", "Player.", "player character", "Spielerfigur", "die Spielerfigur", "Spieler",
     "NPC", "NSC", "Nichtspielerfigur", "neutral", "Rolle: player"],
)
def test_the_role_in_the_game_is_no_background(text: str) -> None:
    result = fill(CandidateProfile(background=text, traits="stur"))

    assert result.profile == CharacterProfile(traits="stur")
    assert result.unusable == (text,)


@pytest.mark.parametrize("text", ["Spielerin am Hof", "Flötenspieler", "Falschspieler aus dem Süden"])
def test_a_background_that_only_sounds_like_a_role_is_kept(text: str) -> None:
    assert fill(CandidateProfile(background=text)).profile.background == text


def test_the_role_words_only_count_as_background() -> None:
    assert fill(CandidateProfile(traits="neutral")).profile.traits == "neutral"
