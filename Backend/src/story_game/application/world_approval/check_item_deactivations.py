"""Decide which proposed deactivations of items hold (no model).

This is settled before duplicates are redirected: what a proposal validly uses
up no longer counts as existing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import EntityKind, StableId, StorySequence, WorldState


@dataclass(frozen=True, slots=True)
class CheckItemDeactivationsRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    handles: Mapping[str, StableId]
    sequence: StorySequence | None
    """Without one (game start) nothing can be deactivated."""


@dataclass(frozen=True, slots=True)
class CheckedDeactivations:
    still_in_use: frozenset[int] = frozenset()
    """Positions in ``deactivated_entities`` of items that stay active."""
    used_up: frozenset[StableId] = frozenset()
    """Items whose deactivation holds."""


class CheckItemDeactivations:
    """An item the same proposal updates or links stays active.

    A deactivation holds for a known handle of an active item that neither
    ``entity_updates`` nor ``added_links`` names. Other invalid deactivations
    are left to the approval, which names their own reason.
    """

    def apply(
        self, request: CheckItemDeactivationsRequest
    ) -> Success[CheckedDeactivations]:
        if request.sequence is None:
            return Success(CheckedDeactivations())
        candidate = request.candidate
        named = {update.handle for update in candidate.entity_updates}
        for link in candidate.added_links:
            named.update((link.source_ref, link.target_ref))
        items = {
            entity.id
            for entity in request.world.active_entities
            if entity.kind is EntityKind.ITEM
        }
        still_in_use: set[int] = set()
        used_up: set[StableId] = set()
        for index, removal in enumerate(candidate.deactivated_entities):
            entity_id = request.handles.get(removal.handle)
            if entity_id not in items:
                continue
            if removal.handle in named:
                still_in_use.add(index)
            else:
                used_up.add(entity_id)
        return Success(CheckedDeactivations(frozenset(still_in_use), frozenset(used_up)))


__all__ = [
    "CheckedDeactivations",
    "CheckItemDeactivations",
    "CheckItemDeactivationsRequest",
]
