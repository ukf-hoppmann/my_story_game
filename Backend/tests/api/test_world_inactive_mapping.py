"""The API document carries ``inactive_at`` for facts and entities."""

from __future__ import annotations

from story_game.api.mappers.state import _world_from_api, _world_to_api
from story_game.domain import (
    EntityKind,
    Fact,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.ids import sid


def test_inactive_at_survives_the_api_roundtrip() -> None:
    lamp = WorldEntity(sid("lamp"), EntityKind.ITEM, "Lampe", inactive_at=StorySequence(4))
    key = WorldEntity(sid("key"), EntityKind.ITEM, "Schlüssel")
    fact = Fact(sid("f"), "Die Lampe ist zerbrochen.", inactive_at=StorySequence(4))
    world = WorldState(entities=(lamp, key), facts=(fact,))

    model = _world_to_api(world)

    assert [item.inactive_at for item in model.entities] == [4, None]
    assert [item.inactive_at for item in model.facts] == [4]
    assert _world_from_api(model) == world
