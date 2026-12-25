"""The API document carries the lifetime of a fact."""

from __future__ import annotations

from story_game.api.mappers.state import _world_from_api, _world_to_api
from story_game.api.schemas.common import FactModel
from story_game.domain import Fact, FactLifetime, WorldState
from tests.ids import sid


def test_the_lifetime_survives_the_api_roundtrip() -> None:
    door = Fact(sid("f1"), "Die Tür steht offen.", lifetime=FactLifetime.SCENE)
    war = Fact(sid("f2"), "Es herrscht Krieg.")
    world = WorldState(facts=(door, war))

    model = _world_to_api(world)

    assert [item.lifetime for item in model.facts] == [
        FactLifetime.SCENE,
        FactLifetime.PERMANENT,
    ]
    assert _world_from_api(model) == world


def test_a_document_without_a_lifetime_means_permanent() -> None:
    model = FactModel.model_validate(
        {"id": str(sid("f").value), "statement": "x", "visibility": {"scope": "public"}}
    )

    assert model.lifetime is FactLifetime.PERMANENT
