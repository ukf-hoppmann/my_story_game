"""Group what is approved or dropped only together (step 3 of the approval).

A move is a removed ``located_in`` link plus an added one for the same source;
kept or dropped as a pair, so a failing new place leaves the old one in place.
An item that is handed over or put down works the same way: its removed
``possesses`` (or ``located_in``) link and the added ``possesses`` or
``located_in`` link for the same item are a pair.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.approval_data import (
    Drop,
    Item,
    ItemKey,
    Unit,
)
from story_game.application.world_approval.keep_last_location import (
    KeepLastLocation,
    KeepLastLocationRequest,
)
from story_game.domain import RelationKind, RemoveLink, StableId, WorldState

LinkEnds = tuple[StableId, RelationKind, StableId]
"""Source, kind and target of a link."""


@dataclass(frozen=True, slots=True)
class GroupChangesRequest:
    world: WorldState
    """The world the links to remove are looked up in."""
    items: tuple[Item, ...]
    attempts: Mapping[ItemKey, LinkEnds]
    """Every added link whose ends resolve, also one that could not be built."""
    drops: Mapping[ItemKey, Drop]


@dataclass(frozen=True, slots=True)
class GroupedChanges:
    units: tuple[Unit, ...]
    """In application order."""
    drops: Mapping[ItemKey, Drop]
    """The request's drops plus removals that cannot hold on their own."""


class GroupChanges:
    """A move is one unit, everything else stands alone.

    A removal without a new place of a figure or creature does not hold
    (``KeepLastLocation``); the rule is skipped with ``None``.
    """

    def __init__(self, last_location: KeepLastLocation | None) -> None:
        self._last_location = last_location

    def apply(self, request: GroupChangesRequest) -> Success[GroupedChanges]:
        by_area: dict[str, list[Item]] = {}
        for item in request.items:
            by_area.setdefault(item.key[0], []).append(item)
        removals = [
            (item, item.operation.link_id)
            for item in by_area.get("removed_links", [])
            if isinstance(item.operation, RemoveLink)
        ]
        pairs = _pairs(request, removals)
        paired = set(pairs.values())
        additions = {item.key: item for item in by_area.get("added_links", [])}
        kept_places = self._kept_places(
            request.world,
            tuple(link_id for item, link_id in removals if item.key not in pairs),
        )
        drops = dict(request.drops)
        units = [
            Unit((item,))
            for item in by_area.get("new_entities", []) + by_area.get("entity_updates", [])
        ]
        for removal, link_id in removals:
            target = pairs.get(removal.key)
            if target is None and link_id in kept_places:
                drops[removal.key] = Drop(DropCause.LOCATION_WITHOUT_SUCCESSOR)
            elif target is None:
                units.append(Unit((removal,)))
            elif target in additions:
                units.append(Unit((removal, additions[target])))
            else:
                # The new place could not even be built: the old one stays.
                drops[removal.key] = Drop(DropCause.PAIR, dependency=target)
        units += [
            Unit((item,))
            for item in by_area.get("added_links", [])
            if item.key not in paired
        ]
        units += [
            Unit((item,))
            for area in ("removed_facts", "added_facts", "deactivated_entities")
            for item in by_area.get(area, [])
        ]
        return Success(GroupedChanges(tuple(units), drops))

    def _kept_places(
        self, world: WorldState, unpaired: tuple[StableId, ...]
    ) -> frozenset[StableId]:
        if self._last_location is None:
            return frozenset()
        return self._last_location.apply(
            KeepLastLocationRequest(world, unpaired)
        ).data


_PLACEMENT = (RelationKind.LOCATED_IN, RelationKind.POSSESSES)
"""Links that say where a thing is or who has it; changing one is a move."""


def _thing(kind: RelationKind, source: StableId, target: StableId) -> StableId:
    """The thing a placement link is about: the item for ``possesses``, else the source."""
    return target if kind is RelationKind.POSSESSES else source


def _pairs(
    request: GroupChangesRequest, removals: list[tuple[Item, StableId]]
) -> dict[ItemKey, ItemKey]:
    """Removal key to the key of the added link that moves the same thing."""
    world_links = {link.id: link for link in request.world.links}
    paired: set[ItemKey] = set()
    pairs: dict[ItemKey, ItemKey] = {}
    for removal, link_id in removals:
        old = world_links.get(link_id)
        if old is None or old.kind not in _PLACEMENT:
            continue
        thing = _thing(old.kind, old.source_id, old.target_id)
        for key, (source, kind, target) in request.attempts.items():
            if key in paired or kind not in _PLACEMENT:
                continue
            if _thing(kind, source, target) != thing:
                continue
            paired.add(key)
            pairs[removal.key] = key
            break
    return pairs


__all__ = ["GroupChanges", "GroupChangesRequest", "GroupedChanges", "LinkEnds"]
