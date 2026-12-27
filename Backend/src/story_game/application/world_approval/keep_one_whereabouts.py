"""Settle which whereabouts of an item counts (no model).

An item has one whereabouts: an owner (``possesses``), a place (``located_in``)
or a container (``contains``). A proposal may name several, or a new one
without removing the old one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.approval_data import Drop, Item, ItemKey
from story_game.application.world_approval.whereabouts import (
    LinkEnd,
    fits,
    link_ends,
    placed_thing,
)
from story_game.domain import (
    AddLink,
    EntityKind,
    EntityLink,
    RelationKind,
    RemoveLink,
    StableId,
    StateOperation,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class KeepOneWhereaboutsRequest:
    world: WorldState
    """The world before the proposal, already holding what is kept."""
    items: tuple[Item, ...]


@dataclass(frozen=True, slots=True)
class OneWhereabouts:
    drops: Mapping[ItemKey, Drop]
    """Added links that do not count."""
    replaced: Mapping[ItemKey, tuple[StateOperation, ...]]
    """Per added link that counts, the removal of the old links it replaces."""


class KeepOneWhereabouts:
    """Keep one added whereabouts per item and remove the ones it replaces.

    Only links the Domain takes take part. The last owner counts, else the last
    place or container. An owner replaces every old whereabouts; a place or
    container does not end an ownership the proposal keeps, then it is dropped.
    An added link equal to the one that counts stays next to it, so it is found
    to be a duplicate.
    """

    def apply(self, request: KeepOneWhereaboutsRequest) -> Success[OneWhereabouts]:
        ends = link_ends(request.world, request.items)
        removed = {
            item.operation.link_id
            for item in request.items
            if isinstance(item.operation, RemoveLink)
        }
        added: dict[StableId, list[tuple[ItemKey, EntityLink]]] = {}
        for item in request.items:
            if not isinstance(item.operation, AddLink):
                continue
            link = item.operation.link
            thing = _placed_item(ends, link)
            if thing is not None:
                added.setdefault(thing, []).append((item.key, link))
        old: dict[StableId, list[EntityLink]] = {}
        for link in request.world.active_links:
            thing = _placed_item(ends, link)
            if thing in added:
                old.setdefault(thing, []).append(link)

        drops: dict[ItemKey, Drop] = {}
        replaced: dict[ItemKey, tuple[StateOperation, ...]] = {}
        for thing, offered in added.items():
            staying = [link for link in old.get(thing, []) if link.id not in removed]
            owners = [(key, link) for key, link in offered if _owns(link)]
            if not owners and any(_owns(link) for link in staying):
                drops.update((key, Drop(DropCause.SUPERSEDED)) for key, _ in offered)
                continue
            winner = (owners or offered)[-1][1]
            same = [key for key, link in offered if _same(link, winner)]
            drops.update(
                (key, Drop(DropCause.SUPERSEDED)) for key, _ in offered if key not in same
            )
            replaced[same[0]] = tuple(
                RemoveLink(link.id) for link in staying if not _same(link, winner)
            )
        return Success(OneWhereabouts(drops, replaced))


def _placed_item(
    ends: Mapping[StableId, LinkEnd], link: EntityLink
) -> StableId | None:
    """The item ``link`` gives a whereabouts, if the Domain takes the link."""
    thing = placed_thing(link.kind, link.source_id, link.target_id)
    source, target = ends.get(link.source_id), ends.get(link.target_id)
    if thing is None or source is None or target is None:
        return None
    if ends[thing].kind is not EntityKind.ITEM or link.source_id == link.target_id:
        return None
    return thing if fits(link.kind, source, target) else None


def _owns(link: EntityLink) -> bool:
    return link.kind is RelationKind.POSSESSES


def _same(first: EntityLink, second: EntityLink) -> bool:
    return (first.source_id, first.kind, first.target_id) == (
        second.source_id,
        second.kind,
        second.target_id,
    )


__all__ = ["KeepOneWhereabouts", "KeepOneWhereaboutsRequest", "OneWhereabouts"]
