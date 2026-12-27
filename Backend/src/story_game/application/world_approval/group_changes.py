"""Group what is approved or dropped only together (step 3 of the approval).

A move is the removed old whereabouts of a thing plus the added new one; kept
or dropped together, so a failing new one leaves the old one in place. For an
item that is an owner, a place or a container.
"""

from __future__ import annotations

from dataclasses import dataclass, field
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
from story_game.application.world_approval.whereabouts import placed_thing
from story_game.domain import (
    EntityKind,
    RelationKind,
    RemoveLink,
    StableId,
    StateOperation,
    WorldState,
)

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
    replaced: Mapping[ItemKey, tuple[StateOperation, ...]] = field(default_factory=dict)
    """Per added link that counts (``KeepOneWhereabouts``), what it replaces."""


@dataclass(frozen=True, slots=True)
class GroupedChanges:
    units: tuple[Unit, ...]
    """In application order."""
    drops: Mapping[ItemKey, Drop]
    """The request's drops plus removals that cannot hold on their own."""


class GroupChanges:
    """A move is one unit, everything else stands alone.

    A removal without a new whereabouts does not hold (``KeepLastLocation``);
    the rule is skipped with ``None``.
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
        additions = {item.key: item for item in by_area.get("added_links", [])}
        pairs = _pairs(request, removals, additions)
        kept_places = self._kept_places(
            request.world,
            tuple(link_id for item, link_id in removals if item.key not in pairs),
        )
        drops = dict(request.drops)
        units = [
            Unit((item,))
            for item in by_area.get("new_entities", []) + by_area.get("entity_updates", [])
        ]
        moves: dict[ItemKey, list[Item]] = {}
        for removal, link_id in removals:
            target = pairs.get(removal.key)
            if target is None and link_id in kept_places:
                drops[removal.key] = Drop(DropCause.LOCATION_WITHOUT_SUCCESSOR)
            elif target is None:
                units.append(Unit((removal,)))
            elif target in additions:
                moves.setdefault(target, []).append(removal)
            else:
                # The new place could not even be built: the old one stays.
                drops[removal.key] = Drop(DropCause.PAIR, dependency=target)
        units += [
            Unit((*found, additions[key]), request.replaced.get(key, ()))
            for key, found in moves.items()
        ]
        units += [
            Unit((item,), request.replaced.get(item.key, ()))
            for item in by_area.get("added_links", [])
            if item.key not in moves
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


def _pairs(
    request: GroupChangesRequest,
    removals: list[tuple[Item, StableId]],
    additions: Mapping[ItemKey, Item],
) -> dict[ItemKey, ItemKey]:
    """Removal key to the key of the added link that moves the same thing.

    A link that counts comes first, then one that could be built, then one that
    only resolved. All old
    links of one thing go with the same new one; a second new link stands
    alone.
    """
    world_links = {link.id: link for link in request.world.links}
    items = {
        entity.id
        for entity in request.world.entities
        if entity.kind is EntityKind.ITEM
    }
    attempts = sorted(
        request.attempts,
        key=lambda key: (key not in request.replaced, key not in additions),
    )
    successors: dict[StableId, ItemKey] = {}
    for key in attempts:
        source, kind, target = request.attempts[key]
        thing = placed_thing(kind, source, target)
        # A container is no new place for a being.
        if thing is not None and (kind is not RelationKind.CONTAINS or thing in items):
            successors.setdefault(thing, key)
    pairs: dict[ItemKey, ItemKey] = {}
    for removal, link_id in removals:
        old = world_links.get(link_id)
        if old is None:
            continue
        thing = placed_thing(old.kind, old.source_id, old.target_id)
        if thing is not None and thing in successors:
            pairs[removal.key] = successors[thing]
    return pairs


__all__ = ["GroupChanges", "GroupChangesRequest", "GroupedChanges", "LinkEnds"]
