"""Decide which items are left behind when the scene moves on (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.world_approval.scene_fact_expiry import scene_moved_on
from story_game.domain import EntityKind, RelationKind, StableId, WorldState


@dataclass(frozen=True, slots=True)
class SceneItemExpiryRequest:
    """The world before the turn, the one with every change of the turn applied
    and the approved scene locations of the turn."""

    previous_world: WorldState
    world: WorldState
    new_scene_location_ids: tuple[StableId, ...]


class SceneItemExpiryPolicy:
    """Name the items that are left behind with this turn.

    On a change of scene (the same as for scene facts) that is every item
    without an owner whose place was in the scene before the turn and is not in
    it now, with what only such an item contains.
    """

    def apply(self, request: SceneItemExpiryRequest) -> Success[tuple[StableId, ...]]:
        new = request.new_scene_location_ids
        if not scene_moved_on(request.previous_world, new):
            return Success(())
        left = set(request.previous_world.scene_location_ids) - set(new)
        links = request.world.active_links
        owned = {l.target_id for l in links if l.kind is RelationKind.POSSESSES}
        places = {
            l.source_id: l.target_id
            for l in links
            if l.kind is RelationKind.LOCATED_IN
        }
        items = [
            entity.id
            for entity in request.world.active_entities
            if entity.kind is EntityKind.ITEM and entity.id not in owned
        ]
        gone = {item for item in items if places.get(item) in left}
        while True:
            held = {
                l.target_id
                for l in links
                if l.kind is RelationKind.CONTAINS
                and l.source_id in gone
                and l.target_id in items
                and l.target_id not in places
            } - gone
            if not held:
                return Success(tuple(item for item in items if item in gone))
            gone |= held


__all__ = ["SceneItemExpiryPolicy", "SceneItemExpiryRequest"]
