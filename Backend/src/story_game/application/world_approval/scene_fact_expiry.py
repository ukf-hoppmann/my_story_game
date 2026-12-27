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


def scene_moved_on(world: WorldState, new: tuple[StableId, ...]) -> bool:
    """Whether the main location of ``world`` is no longer among the ``new``
    scene locations; none at all means the previous scene stays."""
    previous = world.primary_scene_location()
    return previous is not None and bool(new) and previous not in new


class SceneFactExpiryPolicy:
    """Name the scene facts that expire with this turn.

    The scene changes when the previous main location is no longer among the
    new scene locations; another order or an added place is no change. Only
    facts that were active before the turn are named.
    """

    def apply(self, request: SceneFactExpiryRequest) -> Success[tuple[StableId, ...]]:
        if not scene_moved_on(request.world, request.new_scene_location_ids):
            return Success(())
        return Success(
            tuple(
                fact.id
                for fact in request.world.active_facts
                if fact.lifetime is FactLifetime.SCENE
            )
        )


__all__ = ["SceneFactExpiryPolicy", "SceneFactExpiryRequest", "scene_moved_on"]
