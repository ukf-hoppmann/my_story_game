"""Say where something lies that the proposal puts on or into an item (no model).

The extraction writes "the cup is on the chest" as ``located_in``, which the
Domain only takes towards a location. The cup gets the whereabouts of the chest
instead: its owner, else its place or container, else the main scene location
before the turn, else the one after it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause
from story_game.application.llm import CandidateLink, TurnChangeCandidate
from story_game.application.world_approval.approval_data import Drop, Item, ItemKey
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.application.world_approval.whereabouts import (
    LinkEnd,
    fits,
    lies_on,
    link_ends,
    main_scene,
    placed_thing,
)
from story_game.domain import (
    AddLink,
    CreateEntity,
    EntityKind,
    EntityLink,
    RelationKind,
    RemoveLink,
    StableId,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class TranslateItemPlacesRequest:
    world: WorldState
    """The world before the proposal, already holding what is kept."""
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """Every usable reference and what it stands for, duplicates redirected."""
    items: tuple[Item, ...]
    scene: tuple[StableId, ...]
    """The scene references of the proposal that resolve, in order."""
    drops: Mapping[ItemKey, Drop]


@dataclass(frozen=True, slots=True)
class TranslatedPlaces:
    items: tuple[Item, ...]
    drops: Mapping[ItemKey, Drop]
    attempts: Mapping[ItemKey, tuple[StableId, RelationKind, StableId]]
    """The ends of the translated links."""
    cleaned: tuple[CleanedItem, ...] = ()


_Spot = tuple[RelationKind, StableId]
"""How and by what an item is placed: kind and the other end."""


class TranslateItemPlaces:
    """Turn ``located_in`` of an item on an item into the other one's whereabouts.

    What lies on an item that is not stored, or has no whereabouts, is at the
    main scene location. Without any scene the link stays as it was.
    """

    def __init__(self, new_id: Callable[[], StableId]) -> None:
        self._new_id = new_id

    def apply(
        self, request: TranslateItemPlacesRequest
    ) -> Success[TranslatedPlaces]:
        found = _Translation(request)
        items = {item.key: item for item in request.items}
        drops = dict(request.drops)
        attempts: dict[ItemKey, tuple[StableId, RelationKind, StableId]] = {}
        cleaned: list[CleanedItem] = []
        for key, upper, lower, link in found.lying():
            spot = found.whereabouts(lower, {upper})
            if spot is None:
                continue
            kind, other = spot
            source, target = (upper, other) if kind is RelationKind.LOCATED_IN else (other, upper)
            drops.pop(key, None)
            attempts[key] = (source, kind, target)
            items[key] = Item(
                key,
                AddLink(EntityLink(self._new_id(), source, target, kind)),
                link.evidence,
                tuple(found.created & {source, target}),
            )
            cleaned.append(
                CleanedItem(key, CleanCause.PLACED_IN_SCENE, (found.label(other),))
            )
        ordered = sorted(items.values(), key=lambda item: item.key[1])
        return Success(TranslatedPlaces(tuple(ordered), drops, attempts, tuple(cleaned)))


class _Translation:
    """The lookups of one proposal."""

    def __init__(self, request: TranslateItemPlacesRequest) -> None:
        self._request = request
        self._ends = link_ends(request.world, request.items)
        self.created = frozenset(
            item.operation.entity.id
            for item in request.items
            if isinstance(item.operation, CreateEntity)
        )
        self._removed = frozenset(
            item.operation.link_id
            for item in request.items
            if isinstance(item.operation, RemoveLink)
        )
        self._new = {item.local_ref: item for item in request.candidate.new_entities}
        self._before = request.world.primary_scene_location()
        self._after = main_scene(self._ends, request.scene) or self._before

    def lying(self) -> list[tuple[ItemKey, StableId, str, CandidateLink]]:
        """Every added link that puts a usable item on another item: its key,
        the upper item and the reference of the lower one."""
        found = []
        for index, link in enumerate(self._request.candidate.added_links):
            upper = self._request.entity_ids.get(link.source_ref)
            source = None if upper is None else self._ends.get(upper)
            target = self._end(link.target_ref)
            if upper is not None and source and target and lies_on(link.kind, source, target):
                found.append((("added_links", index), upper, link.target_ref, link))
        return found

    def _end(self, reference: str) -> LinkEnd | None:
        """The end a reference stands for, also a new item that is not stored."""
        entity_id = self._request.entity_ids.get(reference)
        if entity_id in self._ends:
            return self._ends[entity_id]
        new = self._new.get(reference)
        return None if new is None else LinkEnd(new.kind, False)

    def whereabouts(self, reference: str, seen: set[StableId]) -> _Spot | None:
        """Where the item behind ``reference`` is after the turn, else the scene."""
        item = self._request.entity_ids.get(reference)
        if item is not None and item not in seen and item in self._ends:
            own = self._own(item, seen | {item})
            if own is not None:
                return own
            if item in self.created:
                return _place(self._after)
        return _place(self._before or self._after)

    def _own(self, item: StableId, seen: set[StableId]) -> _Spot | None:
        """What the proposal or else the world says about ``item``."""
        added: list[_Spot] = []
        lying: list[str] = []
        for index, link in enumerate(self._request.candidate.added_links):
            ids = self._request.entity_ids
            source, target = ids.get(link.source_ref), ids.get(link.target_ref)
            start = None if source is None else self._ends.get(source)
            end = self._end(link.target_ref)
            if start and end and source == item and lies_on(link.kind, start, end):
                lying.append(link.target_ref)
                continue
            if source is None or target is None or start is None:
                continue
            if target not in self._ends:
                continue
            if placed_thing(link.kind, source, target) != item:
                continue
            if fits(link.kind, start, self._ends[target]):
                other = target if link.kind is RelationKind.LOCATED_IN else source
                added.append((link.kind, other))
        owners = [spot for spot in added if spot[0] is RelationKind.POSSESSES]
        if owners:
            return owners[-1]
        stored = [
            link
            for link in self._request.world.active_links
            if placed_thing(link.kind, link.source_id, link.target_id) == item
        ]
        new = bool(added or lying)
        for owned in stored:
            # An ownership the proposal keeps outweighs a new place.
            if owned.kind is RelationKind.POSSESSES and not (
                new and owned.id in self._removed
            ):
                return _spot(owned)
        if added:
            return added[-1]
        if lying:
            return self.whereabouts(lying[-1], seen)
        return _spot(stored[0]) if stored else None

    def label(self, entity_id: StableId) -> str:
        for entity in self._request.world.entities:
            if entity.id == entity_id:
                return entity.label
        for item in self._request.items:
            operation = item.operation
            if isinstance(operation, CreateEntity) and operation.entity.id == entity_id:
                return operation.entity.label
        raise AssertionError("unknown entity")  # pragma: no cover


def _spot(link: EntityLink) -> _Spot:
    if link.kind is RelationKind.LOCATED_IN:
        return link.kind, link.target_id
    return link.kind, link.source_id


def _place(location: StableId | None) -> _Spot | None:
    return None if location is None else (RelationKind.LOCATED_IN, location)


__all__ = ["TranslateItemPlaces", "TranslateItemPlacesRequest", "TranslatedPlaces"]
