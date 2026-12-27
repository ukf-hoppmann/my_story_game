"""Give a new item without whereabouts a place (no model)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from story_game.application.contracts import Success
from story_game.application.world_approval.whereabouts import placed_thing
from story_game.domain import (
    AddLink,
    EntityLink,
    RelationKind,
    StableId,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class PlaceNewItemsRequest:
    world: WorldState
    """The world with every change of the proposal applied."""
    new_items: tuple[StableId, ...]
    """The items the proposal created."""
    place: StableId | None
    """The main scene location, after the turn or else before it."""


class PlaceNewItems:
    """Put every new item nobody has and nothing holds at the main scene location.

    Without a scene it stays without whereabouts.
    """

    def __init__(self, new_id: Callable[[], StableId]) -> None:
        self._new_id = new_id

    def apply(self, request: PlaceNewItemsRequest) -> Success[tuple[AddLink, ...]]:
        if request.place is None:
            return Success(())
        placed = {
            placed_thing(link.kind, link.source_id, link.target_id)
            for link in request.world.active_links
        }
        return Success(
            tuple(
                AddLink(
                    EntityLink(
                        self._new_id(), item, request.place, RelationKind.LOCATED_IN
                    )
                )
                for item in request.new_items
                if item not in placed
            )
        )


__all__ = ["PlaceNewItems", "PlaceNewItemsRequest"]
