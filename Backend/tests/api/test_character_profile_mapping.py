"""The API document carries the profile of a character."""

from __future__ import annotations

import pytest
from pydantic import ValidationError as SchemaError

from story_game.api.mappers.state import _world_from_api, _world_to_api
from story_game.api.schemas.common import CharacterProfileModel, WorldEntityModel
from story_game.domain import (
    PROFILE_FIELD_MAX_LENGTH,
    PROFILE_FIELDS,
    CharacterProfile,
    EntityKind,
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
            WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe"),
        )
    )

    model = _world_to_api(world)

    first, second, lamp = model.entities
    assert first.profile is not None and first.profile.age == "Mitte 30"
    assert first.profile.edited_by_user
    assert second.profile is not None and second.profile.age == ""
    assert lamp.profile is None
    assert _world_from_api(model) == world


def test_a_document_without_a_profile_is_an_empty_one() -> None:
    model = WorldEntityModel.model_validate(
        {"id": str(sid("x").value), "kind": "character", "label": "X"}
    )

    assert model.profile is None


def test_the_api_model_has_exactly_the_domain_fields_and_their_limit() -> None:
    assert tuple(CharacterProfileModel.model_fields) == PROFILE_FIELDS
    for name in PROFILE_FIELDS:
        CharacterProfileModel.model_validate({name: "x" * PROFILE_FIELD_MAX_LENGTH})
        with pytest.raises(SchemaError):
            CharacterProfileModel.model_validate({name: "x" * (PROFILE_FIELD_MAX_LENGTH + 1)})
