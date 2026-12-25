"""Work out which conditions a proposal leaves each entity with.

Only lasting conditions are stored, and an update is a delta: what exists, minus
what it reports as ended, plus what is new. All updates of one entity count
together. ``ApproveWorldChanges`` acts on the answer. No model is involved and
nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.extraction_trace import normalize_name
from story_game.application.llm import (
    CandidateCondition,
    CandidateConditionLifetime,
    CandidateEntityUpdate,
    TurnChangeCandidate,
)
from story_game.domain import (
    Condition,
    InvariantCode,
    StableId,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ResolveConditionChangesRequest:
    """The world, the candidate and the ID every usable reference stands for."""

    world: WorldState
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]


@dataclass(frozen=True, slots=True)
class TrimmedConditions:
    """What was left out of one proposal item, if the item itself is kept."""

    area: str
    index: int
    code: InvariantCode
    names: tuple[str, ...] = field(repr=False)
    """Model text; for the content log only."""


@dataclass(frozen=True, slots=True)
class ResolvedConditions:
    new_entities: Mapping[int, tuple[Condition, ...]]
    """Position in ``new_entities`` to the conditions the new entity gets."""
    updated: Mapping[StableId, tuple[Condition, ...]]
    """All conditions of every existing entity an update touches."""
    emptied: frozenset[int]
    """Positions of updates that held nothing but momentary conditions."""
    trimmed: tuple[TrimmedConditions, ...] = ()


class ResolveConditionChanges:
    """Keep lasting conditions and merge the changes of each existing entity.

    Names compare as in ``normalize_name``. A known name is not added twice, its
    new description applies; without one the old description stays. A condition the proposal both ends and adds counts
    as added. A momentary condition is as if it had not been named.
    """

    def apply(
        self, request: ResolveConditionChangesRequest
    ) -> Success[ResolvedConditions]:
        trimmed: list[TrimmedConditions] = []
        new_entities: dict[int, tuple[Condition, ...]] = {}
        for index, item in enumerate(request.candidate.new_entities):
            new_entities[index] = tuple(map(_condition, _lasting(item.conditions)))
            _note_momentary(trimmed, "new_entities", index, item.conditions)

        existing = {entity.id: entity for entity in request.world.entities}
        grouped: dict[StableId, list[tuple[int, CandidateEntityUpdate]]] = {}
        for index, update in enumerate(request.candidate.entity_updates):
            entity_id = request.entity_ids.get(update.handle)
            if entity_id in existing:
                grouped.setdefault(entity_id, []).append((index, update))

        updated: dict[StableId, tuple[Condition, ...]] = {}
        emptied: set[int] = set()
        for entity_id, updates in grouped.items():
            entity = existing[entity_id]
            updated[entity_id] = _merged(entity, updates)
            for index, update in updates:
                unknown = _unknown_ends(entity, updates, update)
                if _emptied(entity, updates, update):
                    emptied.add(index)
                    continue
                _note_momentary(trimmed, "entity_updates", index, update.added_conditions)
                if unknown:
                    trimmed.append(
                        TrimmedConditions(
                            "entity_updates",
                            index,
                            InvariantCode.CONDITION_UNKNOWN,
                            unknown,
                        )
                    )
        return Success(
            ResolvedConditions(new_entities, updated, frozenset(emptied), tuple(trimmed))
        )


def _condition(candidate: CandidateCondition) -> Condition:
    return Condition(candidate.name, candidate.description)


def _lasting(
    conditions: tuple[CandidateCondition, ...],
) -> tuple[CandidateCondition, ...]:
    return tuple(
        item
        for item in conditions
        if item.lifetime is not CandidateConditionLifetime.MOMENTARY
    )


def _note_momentary(
    trimmed: list[TrimmedConditions],
    area: str,
    index: int,
    conditions: tuple[CandidateCondition, ...],
) -> None:
    names = tuple(
        item.name
        for item in conditions
        if item.lifetime is CandidateConditionLifetime.MOMENTARY
    )
    if names:
        trimmed.append(
            TrimmedConditions(area, index, InvariantCode.MOMENTARY_CONDITION, names)
        )


def _added(
    updates: list[tuple[int, CandidateEntityUpdate]],
) -> dict[str, CandidateCondition]:
    """The lasting additions of all updates by name; the later one wins.

    One without a description keeps the description an earlier one gave.
    """
    added: dict[str, CandidateCondition] = {}
    for _, update in updates:
        for item in _lasting(update.added_conditions):
            key = normalize_name(item.name)
            if item.description or key not in added:
                added[key] = item
    return added


def _merged(
    entity: WorldEntity, updates: list[tuple[int, CandidateEntityUpdate]]
) -> tuple[Condition, ...]:
    added = _added(updates)
    ended = {
        normalize_name(name) for _, update in updates for name in update.ended_conditions
    }
    merged: list[Condition] = []
    known: set[str] = set()
    for condition in entity.conditions:
        key = normalize_name(condition.name)
        known.add(key)
        if key in added:
            merged.append(
                Condition(condition.name, added[key].description or condition.description)
            )
        elif key not in ended:
            merged.append(condition)
    merged.extend(_condition(item) for key, item in added.items() if key not in known)
    return tuple(merged)


def _unknown_ends(
    entity: WorldEntity,
    updates: list[tuple[int, CandidateEntityUpdate]],
    update: CandidateEntityUpdate,
) -> tuple[str, ...]:
    """Ended names the entity does not have and the proposal does not add."""
    known = {normalize_name(item.name) for item in entity.conditions} | set(_added(updates))
    unknown = {
        normalize_name(name): name
        for name in update.ended_conditions
        if normalize_name(name) not in known
    }
    return tuple(unknown.values())


def _emptied(
    entity: WorldEntity,
    updates: list[tuple[int, CandidateEntityUpdate]],
    update: CandidateEntityUpdate,
) -> bool:
    """Whether dropping the momentary conditions leaves the update nothing to say."""
    lasting = _lasting(update.added_conditions)
    if lasting or len(lasting) == len(update.added_conditions):
        return False
    present = {normalize_name(item.name) for item in entity.conditions}
    added = _added(updates)
    if any(
        normalize_name(name) in present and normalize_name(name) not in added
        for name in update.ended_conditions
    ):
        return False
    names = {normalize_name(name) for name in (entity.label, *entity.aliases)}
    return all(normalize_name(alias) in names for alias in update.aliases or ())


__all__ = [
    "ResolveConditionChanges",
    "ResolveConditionChangesRequest",
    "ResolvedConditions",
    "TrimmedConditions",
]
