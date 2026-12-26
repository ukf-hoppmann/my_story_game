"""The gender a model may answer with is a fixed choice, in the words of the prompts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from story_game.application.profile_text import gender_text
from story_game.domain import Gender
from story_game.infrastructure.llm.json_schema import strict_json_schema
from story_game.infrastructure.llm.openai_compatible.wire_profile import (
    WireProfile,
    profile_from_wire,
)


def test_the_schema_offers_every_gender_and_null() -> None:
    schema = strict_json_schema(WireProfile)["properties"]["gender"]

    choice, nothing = schema["anyOf"]
    assert choice["enum"] == [gender_text(gender) for gender in Gender]
    assert nothing == {"type": "null"}


@pytest.mark.parametrize("gender", [*Gender, None])
def test_the_answer_becomes_the_gender_of_the_domain(gender: Gender | None) -> None:
    word = None if gender is None else gender_text(gender)

    assert profile_from_wire(WireProfile(gender=word)).gender is gender


@pytest.mark.parametrize("word", ["er", "sie", "male", "unbekannt", ""])
def test_anything_else_is_no_valid_answer(word: str) -> None:
    with pytest.raises(ValidationError):
        WireProfile(gender=word)
