"""Find the removals that would leave a character or creature nowhere.

A character who leaves without the narration saying where to keeps the old
place. The removal of ``located_in`` stands only when the proposal names a new
place for the same character or creature; whether that new place holds is left
to the approval of the pair. Items are not concerned. No model is involved and
nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import EntityKind, RelationKind, StableId, WorldState


@dataclass(frozen=True, slots=True)
class KeepUnreplacedPlacesRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """The ID every usable reference stands for, duplicates already redirected."""
    link_handles: Mapping[str, StableId]


class KeepUnreplacedPlaces:
    """Name the positions in ``removed_links`` that must not be removed."""

    def apply(self, request: KeepUnreplacedPlacesRequest) -> Success[frozenset[int]]:
        ids = request.entity_ids
        placed = {
            ids[link.source_ref]
            for link in request.candidate.added_links
            if link.kind is RelationKind.LOCATED_IN
            and link.source_ref in ids
            and link.target_ref in ids
        }
        beings = {
            entity.id
            for entity in request.world.entities
            if entity.kind in (EntityKind.CHARACTER, EntityKind.CREATURE)
        }
        places = {
            link.id: link.source_id
            for link in request.world.links
            if link.kind is RelationKind.LOCATED_IN and link.source_id in beings
        }
        kept: set[int] = set()
        for index, removal in enumerate(request.candidate.removed_links):
            source = places.get(request.link_handles.get(removal.handle))
            if source is not None and source not in placed:
                kept.add(index)
        return Success(frozenset(kept))


__all__ = ["KeepUnreplacedPlaces", "KeepUnreplacedPlacesRequest"]
