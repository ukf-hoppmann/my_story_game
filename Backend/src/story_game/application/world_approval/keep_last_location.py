"""Keep the last known place of a figure or creature (no model).

A place removed without a new one would leave it nowhere, so the removal does
not hold. Items may be left without a place.
"""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.domain import EntityKind, RelationKind, StableId, WorldState


@dataclass(frozen=True, slots=True)
class KeepLastLocationRequest:
    world: WorldState
    unpaired_removals: tuple[StableId, ...]
    """IDs of removed links for which the proposal adds no new place."""


class KeepLastLocation:
    """Name the removals that must not hold: a ``located_in`` of a being."""

    def apply(self, request: KeepLastLocationRequest) -> Success[frozenset[StableId]]:
        beings = {
            entity.id
            for entity in request.world.entities
            if entity.kind in (EntityKind.CHARACTER, EntityKind.CREATURE)
        }
        removed = set(request.unpaired_removals)
        return Success(
            frozenset(
                link.id
                for link in request.world.links
                if link.id in removed
                and link.kind is RelationKind.LOCATED_IN
                and link.source_id in beings
            )
        )


__all__ = ["KeepLastLocation", "KeepLastLocationRequest"]
