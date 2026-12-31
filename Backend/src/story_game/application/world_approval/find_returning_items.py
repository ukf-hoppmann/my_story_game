"""Find the items that can come back instead of being made anew (no model)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import (
    EntityKind,
    InactiveReason,
    RelationKind,
    StableId,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class FindReturningItemsRequest:
    world: WorldState
    """The world before the proposal."""
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """Every usable reference and what it stands for."""


class FindReturningItems:
    """The inactive items whose place belongs to the scene before or after the
    turn, and the tidied ones whose former owner does. A used-up item never
    comes back.

    The scene after the turn is what the proposal names, the previous one when
    it names none. An owner is in it by its place before the turn or by the one
    the proposal gives it.
    """

    def apply(
        self, request: FindReturningItemsRequest
    ) -> Success[tuple[WorldEntity, ...]]:
        scene = set(request.world.scene_location_ids) | {
            request.entity_ids[entry.reference]
            for entry in request.candidate.scene
            if entry.reference in request.entity_ids
        }
        there = {
            link.source_id
            for link in request.world.links
            if link.kind is RelationKind.LOCATED_IN and link.target_id in scene
        }
        there |= {
            request.entity_ids[link.source_ref]
            for link in request.candidate.added_links
            if link.kind is RelationKind.LOCATED_IN
            and link.source_ref in request.entity_ids
            and request.entity_ids.get(link.target_ref) in scene
        }
        lying = {
            link.source_id
            for link in request.world.links
            if link.kind is RelationKind.LOCATED_IN and link.target_id in scene
        }
        owned = {
            link.target_id
            for link in request.world.links
            if link.kind is RelationKind.POSSESSES and link.source_id in there
        }
        return Success(
            tuple(
                entity
                for entity in request.world.entities
                if entity.inactive_at is not None
                and entity.kind is EntityKind.ITEM
                and entity.inactive_reason is not InactiveReason.USED_UP
                and (
                    entity.id in lying
                    or (
                        entity.id in owned
                        and entity.inactive_reason is InactiveReason.TIDIED
                    )
                )
            )
        )


__all__ = ["FindReturningItems", "FindReturningItemsRequest"]
