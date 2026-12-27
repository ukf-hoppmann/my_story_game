"""What a link says about where something is, shared by the approval steps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.llm import TurnChangeCandidate
from story_game.application.world_approval.approval_data import Item
from story_game.domain import (
    CreateEntity,
    EntityKind,
    RelationKind,
    StableId,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class LinkEnd:
    """What the fit of a link depends on at one of its ends."""

    kind: EntityKind
    is_actor: bool


def fits(kind: RelationKind, source: LinkEnd, target: LinkEnd) -> bool:
    """Whether the Domain takes a link of ``kind`` between such ends."""
    if kind is RelationKind.POSSESSES:
        return source.is_actor and target.kind is EntityKind.ITEM
    if kind is RelationKind.LOCATED_IN:
        return target.kind is EntityKind.LOCATION
    if kind is RelationKind.CONTAINS:
        return target.kind is not EntityKind.LOCATION
    if kind is RelationKind.MEMBER_OF:
        return target.kind is EntityKind.FACTION
    if kind is RelationKind.KNOWS:
        return source.is_actor and target.is_actor
    return True


def lies_on(kind: RelationKind, source: LinkEnd, target: LinkEnd) -> bool:
    """An item put on or into another one, said as ``located_in``."""
    return (
        kind is RelationKind.LOCATED_IN
        and source.kind is EntityKind.ITEM
        and target.kind is EntityKind.ITEM
    )


def link_ends(
    world: WorldState, items: tuple[Item, ...]
) -> dict[StableId, LinkEnd]:
    """Every entity a link can end at: the active ones and the ones ``items`` create."""
    entities = (
        *world.active_entities,
        *(
            item.operation.entity
            for item in items
            if isinstance(item.operation, CreateEntity)
        ),
    )
    return {entity.id: LinkEnd(entity.kind, entity.is_actor) for entity in entities}


def candidate_ends(
    world: WorldState,
    candidate: TurnChangeCandidate,
    entity_ids: Mapping[str, StableId],
    unusable: frozenset[str] = frozenset(),
) -> dict[str, LinkEnd]:
    """The end every reference of a proposal stands for, before anything is built.

    A new entity counts even when it is not stored, unless it is ``unusable``.
    """
    known = {entity.id: entity for entity in world.active_entities}
    ends = {
        reference: LinkEnd(known[entity_id].kind, known[entity_id].is_actor)
        for reference, entity_id in entity_ids.items()
        if entity_id in known
    }
    for item in candidate.new_entities:
        if item.local_ref not in unusable:
            ends.setdefault(
                item.local_ref,
                LinkEnd(item.kind, item.kind is EntityKind.CHARACTER),
            )
    return ends


def main_scene(
    ends: Mapping[StableId, LinkEnd], scene: tuple[StableId, ...]
) -> StableId | None:
    """The first of the proposed scene entries that is a location."""
    return next(
        (
            entry
            for entry in scene
            if entry in ends and ends[entry].kind is EntityKind.LOCATION
        ),
        None,
    )


def placed_thing[End](kind: RelationKind, source: End, target: End) -> End | None:
    """What the link places, ``None`` for a link that places nothing.

    ``possesses`` and ``contains`` are about their target, ``located_in`` about
    its source.
    """
    if kind is RelationKind.LOCATED_IN:
        return source
    if kind in (RelationKind.POSSESSES, RelationKind.CONTAINS):
        return target
    return None


__all__ = [
    "LinkEnd",
    "candidate_ends",
    "fits",
    "lies_on",
    "link_ends",
    "main_scene",
    "placed_thing",
]
