"""Decide which scene facts stop counting when the scene moves on (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.domain import FactLifetime, StableId, WorldState


@dataclass(frozen=True, slots=True)
class SceneFactExpiryRequest:
    """The world before the turn and the approved scene locations of the turn.

    No new locations means the previous scene stays.
    """

    world: WorldState
    new_scene_location_ids: tuple[StableId, ...]


class SceneFactExpiryPolicy:
    """Name the scene facts that expire with this turn.

    The scene changes when the previous main location is no longer among the
    new scene locations; another order or an added place is no change. Only
    facts that were active before the turn are named.
    """

    def apply(self, request: SceneFactExpiryRequest) -> Success[tuple[StableId, ...]]:
        previous = request.world.primary_scene_location()
        locations = request.new_scene_location_ids
        if previous is None or not locations or previous in locations:
            return Success(())
        return Success(
            tuple(
                fact.id
                for fact in request.world.active_facts
                if fact.lifetime is FactLifetime.SCENE
            )
        )


__all__ = ["SceneFactExpiryPolicy", "SceneFactExpiryRequest"]
