"""Decide which proposed deactivations of items hold (no model).

This is settled before duplicates are redirected: what a proposal validly uses
up no longer counts as existing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.extraction_trace import normalize_name
from story_game.application.llm import TurnChangeCandidate
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
    ApplyConditionChangesRequest,
)
from story_game.application.world_approval.whereabouts import LinkEnd, fits, lies_on
from story_game.domain import (
    EntityKind,
    StableId,
    StorySequence,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class CheckItemDeactivationsRequest:
    world: WorldState
    candidate: TurnChangeCandidate
    handles: Mapping[str, StableId]
    sequence: StorySequence | None
    """Without one (game start) nothing can be deactivated."""
    unusable: frozenset[str] = frozenset()
    """Local references of new entities that are not created."""


@dataclass(frozen=True, slots=True)
class CheckedDeactivations:
    still_in_use: frozenset[int] = frozenset()
    """Positions in ``deactivated_entities`` of items that stay active."""
    used_up: frozenset[StableId] = frozenset()
    """Items whose deactivation holds."""


class CheckItemDeactivations:
    """An item the same proposal stores something about stays active.

    Stored is an update of which something remains (a lasting new condition, an
    ended existing one, a new alias) and a link between references that resolve
    and fit; ``located_in`` of an item on an item counts for the upper one. A
    deactivation holds for a known handle of an active item without either.
    Other invalid deactivations are left to the approval, which names their own
    reason.
    """

    def __init__(self, condition_changes: ApplyConditionChanges) -> None:
        self._condition_changes = condition_changes

    def apply(
        self, request: CheckItemDeactivationsRequest
    ) -> Success[CheckedDeactivations]:
        if request.sequence is None:
            return Success(CheckedDeactivations())
        items = {
            entity.id: entity
            for entity in request.world.active_entities
            if entity.kind is EntityKind.ITEM
        }
        linked = _linked(request)
        updated = self._updated(request, items)
        still_in_use: set[int] = set()
        used_up: set[StableId] = set()
        for index, removal in enumerate(request.candidate.deactivated_entities):
            entity_id = request.handles.get(removal.handle)
            if entity_id not in items:
                continue
            if removal.handle in linked or entity_id in updated:
                still_in_use.add(index)
            else:
                used_up.add(entity_id)
        return Success(CheckedDeactivations(frozenset(still_in_use), frozenset(used_up)))

    def _updated(
        self,
        request: CheckItemDeactivationsRequest,
        items: Mapping[StableId, WorldEntity],
    ) -> frozenset[StableId]:
        """The items of which an update stores something."""
        found: set[StableId] = set()
        for update in request.candidate.entity_updates:
            entity_id = request.handles.get(update.handle)
            item = None if entity_id is None else items.get(entity_id)
            if item is None:
                continue
            changed = self._condition_changes.apply(
                ApplyConditionChangesRequest(
                    item.conditions, update.new_conditions, update.ended_conditions
                )
            ).data
            names = {normalize_name(name) for name in (item.label, *item.aliases)}
            if changed.conditions != item.conditions or any(
                normalize_name(alias) not in names for alias in update.aliases or ()
            ):
                found.add(item.id)
        return frozenset(found)


def _linked(request: CheckItemDeactivationsRequest) -> frozenset[str]:
    """The references that a storable added link names."""
    ends = {
        handle: LinkEnd(entity.kind, entity.is_actor)
        for handle, entity_id in request.handles.items()
        for entity in request.world.active_entities
        if entity.id == entity_id
    }
    for item in request.candidate.new_entities:
        if item.local_ref in request.unusable:
            continue
        ends.setdefault(
            item.local_ref, LinkEnd(item.kind, item.kind is EntityKind.CHARACTER)
        )
    things = {
        item.local_ref
        for item in request.candidate.new_entities
        if item.is_no_thing
    }
    named: set[str] = set()
    for link in request.candidate.added_links:
        source, target = ends.get(link.source_ref), ends.get(link.target_ref)
        if source is None or target is None or link.source_ref == link.target_ref:
            continue
        if lies_on(link.kind, source, target):
            # What it lies on is not named by the translated link.
            named.add(link.source_ref)
        elif fits(link.kind, source, target) and not things & {
            link.source_ref,
            link.target_ref,
        }:
            named.update((link.source_ref, link.target_ref))
    return frozenset(named)


__all__ = [
    "CheckedDeactivations",
    "CheckItemDeactivations",
    "CheckItemDeactivationsRequest",
]
