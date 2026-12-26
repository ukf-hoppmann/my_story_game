"""The API document carries the profile of a character."""

from __future__ import annotations

import pytest
from pydantic import ValidationError as SchemaError

from story_game.api.mappers.state import _world_from_api, _world_to_api, profile_from_api
from story_game.api.schemas.common import CharacterProfileModel, WorldEntityModel
from story_game.domain import (
    PROFILE_FIELD_MAX_LENGTH,
    PROFILE_FIELDS,
    PROFILE_TEXT_FIELDS,
    CharacterProfile,
    EntityKind,
    Gender,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def test_the_profile_survives_the_api_roundtrip() -> None:
    brina = WorldEntity(
        sid("brina"),
        EntityKind.CHARACTER,
        "Brina",
        profile=CharacterProfile(age="Mitte 30", abilities="schwimmt", edited_by_user=True),
    )
    world = WorldState(
        entities=(
            brina,
            WorldEntity(sid("odo"), EntityKind.CHARACTER, "Odo"),
            WorldEntity(
                sid("marte"),
                EntityKind.CHARACTER,
                "Marte",
                profile=CharacterProfile(name_settled=True),
            ),
            WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe"),
        )
    )

    model = _world_to_api(world)

    first, second, third, lamp = model.entities
    assert first.profile is not None and first.profile.age == "Mitte 30"
    assert first.profile.edited_by_user
    assert second.profile is not None and second.profile.age == ""
    assert (second.profile.name_settled, third.profile.name_settled) == (False, True)
    assert lamp.profile is None
    assert _world_from_api(model) == world


def test_a_document_without_a_profile_is_an_empty_one() -> None:
    model = WorldEntityModel.model_validate(
        {"id": str(sid("x").value), "kind": "character", "label": "X"}
    )

    assert model.profile is None


def test_the_api_model_has_exactly_the_domain_fields_and_their_limit() -> None:
    assert tuple(CharacterProfileModel.model_fields) == PROFILE_FIELDS
    for name in PROFILE_TEXT_FIELDS:
        CharacterProfileModel.model_validate({name: "x" * PROFILE_FIELD_MAX_LENGTH})
        with pytest.raises(SchemaError):
            CharacterProfileModel.model_validate({name: "x" * (PROFILE_FIELD_MAX_LENGTH + 1)})


@pytest.mark.parametrize("gender", [*Gender, None])
def test_the_gender_is_a_choice_and_empty_when_not_known(gender: Gender | None) -> None:
    sent = "" if gender is None else gender.value

    model = CharacterProfileModel.model_validate({"gender": sent})

    assert profile_from_api(model) == CharacterProfile(gender=gender)
    assert model.model_dump(mode="json")["gender"] == sent


@pytest.mark.parametrize("text", ["er", "weiblich", "unbekannt"])
def test_any_other_gender_is_rejected(text: str) -> None:
    with pytest.raises(SchemaError):
        CharacterProfileModel.model_validate({"gender": text})
