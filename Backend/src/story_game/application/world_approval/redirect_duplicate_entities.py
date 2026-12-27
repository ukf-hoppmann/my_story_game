"""Find the new entities of a proposal that already exist.

The extraction often proposes something again that the world already holds.
This step only recognises it, by name or by the handle the model put into
``same_as``: it says which local reference has to point at
which entity instead and which aliases each touched entity keeps.
``ApproveWorldChanges`` acts on the answer. No model is involved and nothing is
written.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.extraction_trace import normalize_name
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.domain import (
    EntityKind,
    RelationKind,
    StableId,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class RedirectDuplicateEntitiesRequest:
    """The world, the candidate and the ID every usable reference stands for.

    ``entity_ids`` holds handles and local references; a new entity whose local
    reference is missing there is unusable and neither redirected nor a target.
    ``handles`` holds the register handles alone: only they are valid in
    ``same_as``.
    """

    world: WorldState
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    handles: Mapping[str, StableId] = field(default_factory=dict)
    used_up: frozenset[StableId] = frozenset()
    """Entities the proposal validly deactivates; they do not count as existing."""
    labels: Mapping[StableId, str] = field(default_factory=dict)
    """The new label of every existing character the proposal gives its name."""
    returnable: tuple[WorldEntity, ...] = ()
    """Inactive items that may come back; an active match comes first."""


@dataclass(frozen=True, slots=True)
class Redirect:
    """One new entity that is not created."""

    index: int
    """Position in ``new_entities``."""
    target_index: int | None
    """Position of the earlier new entity it points at; ``None`` if it exists."""
    cause: DropCause = DropCause.DUPLICATE_NAME
    """Found by name (``DUPLICATE_NAME``), by the model's ``same_as``, or a
    ``RETURNED`` item, which the approval makes active again."""


@dataclass(frozen=True, slots=True)
class RedirectedEntities:
    entity_ids: Mapping[str, StableId]
    """The request's references, the duplicates pointing at their target."""
    redirects: tuple[Redirect, ...] = ()
    aliases: Mapping[StableId, tuple[str, ...]] = field(default_factory=dict)
    """All aliases of every entity an update, a new label or a redirect touches:
    the label it had, its own, those of all updates of the proposal, then those
    of the redirects."""
    gained: tuple[StableId, ...] = ()
    """Existing entities that got an alias through a redirect."""


@dataclass(slots=True)
class _Known:
    """An entity a later new one can turn out to be."""

    id: StableId
    kind: EntityKind
    names: set[str]
    label: str
    own_aliases: tuple[str, ...]
    index: int | None = None
    given: set[str] = field(default_factory=set)
    """Names only this proposal gives it, in an update."""


class RedirectDuplicateEntities:
    """Redirect new entities to an existing one or an earlier new one.

    Character and creature count as the same kind. Names compare by label or
    alias, ignoring case and, for characters, an addition in parentheses. The
    first match in world order wins, then the order of the proposal. The names
    and aliases the proposal itself gives an existing entity count too, unless
    another entity of the same kind already has them.

    An item only matches one the proposal does not take from someone: the
    existing one has no owner, or the proposal gives the new one no other.
    Other kinds go first, so that owners are compared after their redirect.

    Only when no name matches, ``same_as`` counts: a register handle of an
    active entity of the same kind, without the owner condition. Anything else
    in it is ignored.

    An item the model does not call a thing of its own can be redirected but is
    no target for a later new one.
    """

    def apply(
        self, request: RedirectDuplicateEntitiesRequest
    ) -> Success[RedirectedEntities]:
        entity_ids = dict(request.entity_ids)
        known = [
            _Known(
                entity.id,
                entity.kind,
                _keys(entity.kind, entity.label, entity.aliases),
                request.labels.get(entity.id, entity.label),
                (
                    (entity.label, *entity.aliases)
                    if entity.id in request.labels
                    else entity.aliases
                ),
            )
            for entity in request.world.active_entities
            if entity.id not in request.used_up
        ]
        existing = {other.id: other for other in known}
        _add_given_names(request, existing)
        back = {entity.id for entity in request.returnable}
        known += [
            _Known(
                entity.id,
                entity.kind,
                _keys(entity.kind, entity.label, entity.aliases),
                entity.label,
                entity.aliases,
            )
            for entity in request.returnable
        ]
        redirects: list[Redirect] = []
        added: dict[StableId, list[str]] = {}
        proposed = tuple(enumerate(request.candidate.new_entities))
        for index, item in sorted(proposed, key=lambda pair: pair[1].kind is EntityKind.ITEM):
            if item.local_ref not in entity_ids:
                continue
            own_id = entity_ids[item.local_ref]
            names = _keys(item.kind, item.label, item.aliases)
            matches = (other for other in known if _same(item, names, other))
            if item.kind is EntityKind.ITEM:
                given = _given_owners(request.candidate, entity_ids, own_id)
                matches = (
                    other
                    for other in matches
                    if _may_be(given, _owners(request, entity_ids, other))
                )
            found = next(matches, None)
            cause = DropCause.DUPLICATE_NAME
            if found is None and item.same_as is not None and item.same_as in request.handles:
                marked = existing.get(request.handles[item.same_as])
                if marked is not None and same_kind(item.kind, marked.kind):
                    found, cause = marked, DropCause.SAME_AS
            if found is None and item.is_no_thing:
                continue  # Not stored, so nothing later can be it.
            if found is None:
                known.append(
                    _Known(own_id, item.kind, names, item.label, item.aliases, index)
                )
                continue
            entity_ids[item.local_ref] = found.id
            for name in (item.label, *item.aliases):
                key = name_key(item.kind, name)
                if key not in found.names:
                    found.names.add(key)
                    added.setdefault(found.id, []).append(name)
            if found.id in back:
                cause = DropCause.RETURNED
            redirects.append(Redirect(index, found.index, cause))
        redirects.sort(key=lambda redirect: redirect.index)
        updated = _update_aliases(request.candidate, entity_ids)
        aliases = {
            other.id: _union(
                other.label,
                (*other.own_aliases, *updated.get(other.id, ()), *added.get(other.id, ())),
            )
            for other in known
            if other.id in updated or other.id in added or other.id in request.labels
        }
        gained = tuple(
            other.id for other in known if other.index is None and other.id in added
        )
        return Success(RedirectedEntities(entity_ids, tuple(redirects), aliases, gained))


def _add_given_names(
    request: RedirectDuplicateEntitiesRequest, existing: Mapping[StableId, _Known]
) -> None:
    """Remember the names the updates give, each for the first entity only."""
    given = [
        (existing[entity_id], name) for entity_id, name in request.labels.items()
        if entity_id in existing
    ]
    given += [
        (existing[request.handles[update.handle]], alias)
        for update in request.candidate.entity_updates
        if request.handles.get(update.handle) in existing
        for alias in update.aliases or ()
    ]
    for entity, name in given:
        key = name_key(entity.kind, name)
        if not any(
            same_kind(entity.kind, other.kind) and key in other.names | other.given
            for other in existing.values()
        ):
            entity.given.add(key)


def _update_aliases(
    candidate: TurnChangeCandidate, entity_ids: Mapping[str, StableId]
) -> dict[StableId, list[str]]:
    """The aliases all updates of the proposal name, per entity."""
    named: dict[StableId, list[str]] = {}
    for update in candidate.entity_updates:
        if update.handle in entity_ids:
            named.setdefault(entity_ids[update.handle], []).extend(update.aliases or ())
    return named


def _union(label: str, aliases: tuple[str, ...]) -> tuple[str, ...]:
    """``aliases`` in order, without the label and without repeated names."""
    seen = {normalize_name(label)}
    kept: list[str] = []
    for alias in aliases:
        if normalize_name(alias) not in seen:
            seen.add(normalize_name(alias))
            kept.append(alias)
    return tuple(kept)


def _given_owners(
    candidate: TurnChangeCandidate,
    entity_ids: Mapping[str, StableId],
    item_id: StableId,
) -> set[StableId]:
    """Who the proposal says possesses the item now standing for ``item_id``."""
    return {
        entity_ids[link.source_ref]
        for link in candidate.added_links
        if link.kind is RelationKind.POSSESSES
        and link.source_ref in entity_ids
        and entity_ids.get(link.target_ref) == item_id
    }


def _owners(
    request: RedirectDuplicateEntitiesRequest,
    entity_ids: Mapping[str, StableId],
    item: _Known,
) -> set[StableId]:
    """Owners of a possible target: from the proposal if new, else from the world."""
    if item.index is not None:
        return _given_owners(request.candidate, entity_ids, item.id)
    return {
        link.source_id
        for link in request.world.active_links
        if link.kind is RelationKind.POSSESSES and link.target_id == item.id
    }


def _may_be(given: set[StableId], owners: set[StableId]) -> bool:
    return not owners or given <= owners


_BEINGS = (EntityKind.CHARACTER, EntityKind.CREATURE)

_ADDITION = re.compile(r"\s*\([^()]*\)\s*$")


def name_key(kind: EntityKind, name: str) -> str:
    """The form under which two names of an entity of ``kind`` are equal."""
    if kind is EntityKind.CHARACTER:
        name = _ADDITION.sub("", name) or name
    return normalize_name(name)


def _keys(kind: EntityKind, label: str, aliases: tuple[str, ...]) -> set[str]:
    return {name_key(kind, name) for name in (label, *aliases)}


def same_kind(first: EntityKind, second: EntityKind) -> bool:
    """Whether entities of these kinds can be the same one."""
    return first is second or (first in _BEINGS and second in _BEINGS)


def _same(item: CandidateEntity, names: set[str], other: _Known) -> bool:
    return same_kind(item.kind, other.kind) and not names.isdisjoint(
        other.names | other.given
    )
