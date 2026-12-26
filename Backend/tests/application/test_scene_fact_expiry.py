"""Which scene facts expire when the scene moves on."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.world_approval.scene_fact_expiry import (
    SceneFactExpiryPolicy,
    SceneFactExpiryRequest,
)
from story_game.domain import (
    EntityKind,
    Fact,
    FactLifetime,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.ids import sid

HALL = WorldEntity(sid("hall"), EntityKind.LOCATION, "Halle")
YARD = WorldEntity(sid("yard"), EntityKind.LOCATION, "Hof")
GONE = WorldEntity(sid("gone"), EntityKind.ITEM, "Krug", inactive_at=StorySequence(1))

SCENE_FACT = Fact(sid("scene"), "Die Tür steht offen.", lifetime=FactLifetime.SCENE)
WORLD = WorldState(
    entities=(HALL, YARD, GONE),
    facts=(
        SCENE_FACT,
        Fact(sid("lasting"), "Es herrscht Krieg."),
        replace(SCENE_FACT, id=sid("old"), inactive_at=StorySequence(1)),
        replace(SCENE_FACT, id=sid("hidden"), subject_id=GONE.id),
    ),
    scene_location_ids=(HALL.id,),
)


def expiring(world: WorldState, *locations) -> tuple:
    result = SceneFactExpiryPolicy().apply(
        SceneFactExpiryRequest(world, tuple(item.id for item in locations))
    )
    assert isinstance(result, Success), result
    return result.data


def test_only_active_scene_facts_expire_when_the_main_location_is_left() -> None:
    assert expiring(WORLD, YARD) == (SCENE_FACT.id,)


@pytest.mark.parametrize(
    "locations", [(HALL,), (HALL, YARD), (YARD, HALL), ()]
)
def test_nothing_expires_while_the_main_location_stays_or_no_scene_is_given(locations) -> None:
    assert expiring(WORLD, *locations) == ()


def test_nothing_expires_without_a_previous_scene() -> None:
    assert expiring(replace(WORLD, scene_location_ids=()), YARD) == ()
