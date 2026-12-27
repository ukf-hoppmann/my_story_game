"""Keep the last known whereabouts of a being or an item (no model).

A place, owner or container removed without a new one would leave it nowhere,
so the removal does not hold.
"""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.world_approval.whereabouts import placed_thing
from story_game.domain import EntityKind, RelationKind, StableId, WorldState

_KEPT = (EntityKind.CHARACTER, EntityKind.CREATURE, EntityKind.ITEM)


@dataclass(frozen=True, slots=True)
class KeepLastLocationRequest:
    world: WorldState
    unpaired_removals: tuple[StableId, ...]
    """IDs of removed links for which the proposal adds no new whereabouts."""


class KeepLastLocation:
    """Name the removals that must not hold.

    That is a ``located_in`` of a being or an item, and the ``possesses`` or
    ``contains`` link that says where an item is.
    """

    def apply(self, request: KeepLastLocationRequest) -> Success[frozenset[StableId]]:
        kinds = {entity.id: entity.kind for entity in request.world.entities}
        removed = set(request.unpaired_removals)
        kept: set[StableId] = set()
        for link in request.world.links:
            if link.id not in removed:
                continue
            thing = placed_thing(link.kind, link.source_id, link.target_id)
            if thing is None:
                continue
            # ``possesses`` and ``contains`` only place items.
            allowed = _KEPT if link.kind is RelationKind.LOCATED_IN else (EntityKind.ITEM,)
            if kinds.get(thing) in allowed:
                kept.add(link.id)
        return Success(frozenset(kept))


__all__ = ["KeepLastLocation", "KeepLastLocationRequest"]
