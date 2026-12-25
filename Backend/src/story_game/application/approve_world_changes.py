"""Approve one untrusted candidate of world changes item by item.

This is the shared funnel behind every turn extraction variant and the initial
extraction at game start: it resolves handles and local references, builds the
state operations, drops what cannot be resolved or violates a Domain invariant
(with everything that depends on it) and hands back the rest. Handles in stored
text are replaced before any check, fixed rules without a model drop what is
obviously wrong, and only lasting conditions are stored. A change of scene also
deactivates the scene facts the expiry policy names. Nothing here writes state.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    DropCause,
    NullDiagnosticsLog,
    ProposalApproved,
    ProposalItemDropped,
    ProposalItemTrimmed,
    ProposalOrigin,
    ProposalPartiallyApproved,
    RefShape,
    ref_shape,
)
from story_game.application.drop_duplicate_facts import (
    DropDuplicateFacts,
    DropDuplicateFactsRequest,
)
from story_game.application.find_body_part_items import (
    FindBodyPartItems,
    FindBodyPartItemsRequest,
)
from story_game.application.find_items_in_use import (
    FindItemsInUse,
    FindItemsInUseRequest,
)
from story_game.application.keep_unreplaced_places import (
    KeepUnreplacedPlaces,
    KeepUnreplacedPlacesRequest,
)
from story_game.application.llm import CandidateLifetime, TurnChangeCandidate
from story_game.application.redirect_duplicate_entities import (
    RedirectDuplicateEntities,
    RedirectDuplicateEntitiesRequest,
    RedirectedEntities,
)
from story_game.application.replace_handles_in_text import (
    ReplaceHandlesInText,
    ReplaceHandlesInTextRequest,
    TrimmedHandles,
)
from story_game.application.resolve_condition_changes import (
    ResolveConditionChanges,
    ResolveConditionChangesRequest,
    ResolvedConditions,
    TrimmedConditions,
)
from story_game.application.scene_fact_expiry import (
    SceneFactExpiryPolicy,
    SceneFactExpiryRequest,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    CreateEntity,
    DeactivateEntity,
    DeactivateFact,
    DomainError,
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    InvariantCode,
    RelationKind,
    RemoveFact,
    RemoveLink,
    SetSceneLocations,
    StableId,
    StateOperation,
    StorySequence,
    UpdateEntity,
    ValidationError,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ApproveWorldChangesRequest:
    """The world to approve against, the candidate and how it names things.

    The handle mappings turn the short handles of a comparison call back into
    stable IDs; at game start there are none, so they stay empty.
    """

    world: WorldState
    candidate: TurnChangeCandidate
    origin: ProposalOrigin
    entity_handles: Mapping[str, StableId] = None  # type: ignore[assignment]
    link_handles: Mapping[str, StableId] = None  # type: ignore[assignment]
    fact_handles: Mapping[str, StableId] = None  # type: ignore[assignment]
    sequence: StorySequence | None = None
    """Number of the turn the changes belong to; stamps a deactivation. Without
    one (game start) a deactivation is dropped and no scene fact expires."""

    def __post_init__(self) -> None:
        for name in ("entity_handles", "link_handles", "fact_handles"):
            if getattr(self, name) is None:
                object.__setattr__(self, name, {})


@dataclass(frozen=True, slots=True)
class ApprovedOperation:
    """One approved operation together with the quote the model offered for it."""

    operation: StateOperation
    evidence: str | None


@dataclass(frozen=True, slots=True)
class DroppedItem:
    """One proposal item that was left out, and why (free of model text)."""

    area: str
    index: int
    cause: DropCause
    code: InvariantCode | None = None


@dataclass(frozen=True, slots=True)
class ApprovedWorldChanges:
    """What may be applied, in application order, and what was dropped."""

    operations: tuple[ApprovedOperation, ...]
    dropped: tuple[DroppedItem, ...] = ()
    expired: tuple[DeactivateFact, ...] = ()
    """Scene facts the change of scene ends, to be applied after ``operations``.
    They are no items of the proposal and are not counted as such."""


ItemKey = tuple[str, int]
"""Area and position of one proposal item, e.g. ``("added_links", 2)``."""

_AREAS = (
    "new_entities",
    "entity_updates",
    "removed_links",
    "added_links",
    "removed_facts",
    "added_facts",
    "deactivated_entities",
    "scene",
)


class _UnknownReference(Exception):
    """A handle or local reference the proposal cannot resolve.

    ``str(error)`` is the user-facing text and may contain the model's value;
    the diagnostics only get ``area``, ``shape`` and ``code`` (a domain code).
    """

    def __init__(self, message: str, *, shape: RefShape | None = None) -> None:
        super().__init__(message)
        self.shape = shape


class _Unusable(Exception):
    """A reference to a new entity that was itself dropped for its local reference."""

    def __init__(self, entity: ItemKey) -> None:
        super().__init__("unusable reference")
        self.entity = entity


@dataclass(slots=True)
class _Drop:
    """Why one proposal item was left out (text-free except ``reason``)."""

    cause: DropCause
    code: InvariantCode | None = None
    ref_shape: RefShape | None = None
    dependency: ItemKey | None = None
    reason: str | None = None
    """Domain or user-facing text; goes to the content log only."""


@dataclass(frozen=True, slots=True)
class _Item:
    """One proposal item that could be turned into a state operation."""

    key: ItemKey
    operation: StateOperation
    evidence: str | None
    needs: tuple[StableId, ...] = ()
    """IDs of new entities of this proposal the operation refers to."""


@dataclass(frozen=True, slots=True)
class _Unit:
    """Items that are approved or dropped together, in application order."""

    items: tuple[_Item, ...]


@dataclass(frozen=True, slots=True)
class _Folded:
    units: tuple[_Unit, ...]
    scene: tuple[tuple[StableId, _Item], ...]
    drops: dict[ItemKey, _Drop]
    conflict: dict[ItemKey, _Drop] | None


class _References:
    """Resolve the references of one proposal and remember what an item needs."""

    def __init__(
        self,
        entities: dict[str, StableId],
        poisoned: dict[str, ItemKey],
        new_entities: dict[StableId, ItemKey],
    ) -> None:
        self.entities = entities
        self.poisoned = poisoned
        self.new_entities = new_entities
        self.needs: list[StableId] = []

    def entity(self, reference: str) -> StableId:
        if reference in self.poisoned:
            raise _Unusable(self.poisoned[reference])
        found = _resolve(reference, self.entities)
        if found in self.new_entities:
            self.needs.append(found)
        return found

    def take_needs(self) -> tuple[StableId, ...]:
        needs, self.needs = tuple(dict.fromkeys(self.needs)), []
        return needs


class ApproveWorldChanges:
    """Resolve and approve a candidate of world changes item by item.

    A new entity that already exists, recognised by its name or its ``same_as``,
    is not created; what refers to it points at the existing one
    (``RedirectDuplicateEntities``). An item that cannot be resolved or violates
    a Domain invariant is dropped with everything that depends on it; the rest is
    approved. Which conditions an entity ends up with is decided by
    ``ResolveConditionChanges``. There is no threshold, so even an almost entirely invalid candidate yields a result.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        redirect_duplicates: RedirectDuplicateEntities = RedirectDuplicateEntities(),
        scene_fact_expiry: SceneFactExpiryPolicy = SceneFactExpiryPolicy(),
        condition_changes: ResolveConditionChanges = ResolveConditionChanges(),
        handles_in_text: ReplaceHandlesInText = ReplaceHandlesInText(),
        duplicate_facts: DropDuplicateFacts = DropDuplicateFacts(),
        body_part_items: FindBodyPartItems = FindBodyPartItems(),
        items_in_use: FindItemsInUse = FindItemsInUse(),
        unreplaced_places: KeepUnreplacedPlaces = KeepUnreplacedPlaces(),
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics
        self._redirect_duplicates = redirect_duplicates
        self._scene_fact_expiry = scene_fact_expiry
        self._condition_changes = condition_changes
        self._handles_in_text = handles_in_text
        self._duplicate_facts = duplicate_facts
        self._body_part_items = body_part_items
        self._items_in_use = items_in_use
        self._unreplaced_places = unreplaced_places

    def apply(
        self, request: ApproveWorldChangesRequest
    ) -> Success[ApprovedWorldChanges]:
        world = request.world
        handles = self._handles_in_text.apply(
            ReplaceHandlesInTextRequest(
                world,
                request.candidate,
                request.entity_handles,
                request.link_handles,
                request.fact_handles,
            )
        ).data
        request = replace(request, candidate=handles.candidate)
        candidate = request.candidate
        drops: dict[ItemKey, _Drop] = {}
        references = self._entity_references(request, drops)
        redirected = self._redirect(request, references, drops)
        self._reject_body_parts(request, references, drops)
        entity_ids = references.entities
        conditions = self._condition_changes.apply(
            ResolveConditionChangesRequest(world, candidate, entity_ids)
        ).data
        in_use = self._items_in_use.apply(
            FindItemsInUseRequest(candidate, entity_ids)
        ).data
        kept_places = self._unreplaced_places.apply(
            KeepUnreplacedPlacesRequest(
                world, candidate, entity_ids, request.link_handles
            )
        ).data
        built = _Built(references, drops)
        self._build(
            request, references, built, redirected.aliases, conditions, in_use, kept_places
        )
        units = self._units(built, world)

        keep_names = self._alias_updates(world, redirected)
        for operation in keep_names:
            world = world.apply_operation(operation)

        merged = frozenset(
            entity_ids[reference]
            for reference in (
                candidate.new_entities[redirect.index].local_ref
                for redirect in redirected.redirects
            )
            if reference in entity_ids
        )
        folded = self._fold(world, units, built.scene, drops, merged)
        scene_ops = self._scene_operation(folded)
        operations = [ApprovedOperation(operation, None) for operation in keep_names]
        operations += [
            ApprovedOperation(item.operation, item.evidence)
            for unit in folded.units
            for item in unit.items
        ]
        if scene_ops is not None:
            operations.append(scene_ops)
        expired = self._expired_facts(request, operations, folded)
        # Only now is it known which facts the turn ends and which it adds.
        operations = self._without_duplicate_facts(request, operations, expired, folded)

        self._report_drops(request, entity_ids, folded.drops)
        self._report_trimmed(
            request, (*handles.trimmed, *conditions.trimmed), folded.drops
        )
        total = sum(len(getattr(request.candidate, area)) for area in _AREAS)
        self._diagnostics.record(
            ProposalApproved(
                proposal=request.origin,
                approved=total - len(folded.drops),
                dropped=len(folded.drops),
            )
        )
        dropped = tuple(
            DroppedItem(key[0], key[1], drop.cause, drop.code)
            for key, drop in sorted(
                folded.drops.items(), key=lambda pair: (_AREAS.index(pair[0][0]), pair[0][1])
            )
        )
        return Success(ApprovedWorldChanges(tuple(operations), dropped, expired))

    def _expired_facts(
        self,
        request: ApproveWorldChangesRequest,
        operations: list[ApprovedOperation],
        folded: _Folded,
    ) -> tuple[DeactivateFact, ...]:
        """Deactivations for the facts the policy names and the turn still holds."""
        if request.sequence is None:
            return ()
        named = self._scene_fact_expiry.apply(
            SceneFactExpiryRequest(
                request.world, tuple(location for location, _ in folded.scene)
            )
        ).data
        removed = {
            item.operation.fact_id
            for item in operations
            if isinstance(item.operation, RemoveFact)
        }
        return tuple(
            DeactivateFact(fact_id, request.sequence)
            for fact_id in named
            if fact_id not in removed
        )

    def _without_duplicate_facts(
        self,
        request: ApproveWorldChangesRequest,
        operations: list[ApprovedOperation],
        expired: tuple[DeactivateFact, ...],
        folded: _Folded,
    ) -> list[ApprovedOperation]:
        """Drop the approved new facts that repeat one that stays."""
        items = {
            item.operation.fact.id: item.key
            for unit in folded.units
            for item in unit.items
            if isinstance(item.operation, AddFact)
        }
        ended = {
            item.operation.fact_id
            for item in operations
            if isinstance(item.operation, RemoveFact)
        } | {operation.fact_id for operation in expired}
        duplicates = self._duplicate_facts.apply(
            DropDuplicateFactsRequest(
                request.world,
                tuple(
                    item.operation.fact
                    for item in operations
                    if isinstance(item.operation, AddFact)
                ),
                frozenset(ended),
            )
        ).data
        for fact_id in duplicates:
            folded.drops[items[fact_id]] = _Drop(
                DropCause.INVARIANT, InvariantCode.DUPLICATE_FACT
            )
        return [
            item
            for item in operations
            if not (
                isinstance(item.operation, AddFact)
                and item.operation.fact.id in duplicates
            )
        ]

    # ------------------------------------------------------------ references

    def _entity_references(
        self, request: ApproveWorldChangesRequest, drops: dict[ItemKey, _Drop]
    ) -> _References:
        """Map every usable entity reference of this turn to a stable ID.

        A local reference that shadows a handle or is used twice is unusable:
        every entity item with it is dropped, and so is everything naming it.
        """
        candidate = request.candidate
        counts: dict[str, int] = {}
        for item in candidate.new_entities:
            counts[item.local_ref] = counts.get(item.local_ref, 0) + 1
        known = dict(request.entity_handles)
        entities = dict(known)
        poisoned: dict[str, ItemKey] = {}
        new_entities: dict[StableId, ItemKey] = {}
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if item.local_ref in known or counts[item.local_ref] > 1:
                poisoned.setdefault(item.local_ref, key)
                drops[key] = _Drop(
                    DropCause.INVARIANT,
                    code=InvariantCode.DUPLICATE_ID,
                    ref_shape=ref_shape(item.local_ref),
                    reason=f"Die lokale Referenz {item.local_ref!r} ist bereits vergeben.",
                )
                continue
            entities[item.local_ref] = self._new_id()
            new_entities[entities[item.local_ref]] = key
        for reference in poisoned:
            entities.pop(reference, None)
        return _References(entities, poisoned, new_entities)

    def _redirect(
        self,
        request: ApproveWorldChangesRequest,
        refs: _References,
        drops: dict[ItemKey, _Drop],
    ) -> RedirectedEntities:
        """Point duplicates at their target; each counts as a dropped item."""
        found = self._redirect_duplicates.apply(
            RedirectDuplicateEntitiesRequest(
                request.world, request.candidate, refs.entities, request.entity_handles
            )
        ).data
        refs.entities = dict(found.entity_ids)
        for redirect in found.redirects:
            target = redirect.target_index
            drops["new_entities", redirect.index] = _Drop(
                redirect.cause,
                dependency=None if target is None else ("new_entities", target),
            )
        return found

    def _reject_body_parts(
        self,
        request: ApproveWorldChangesRequest,
        refs: _References,
        drops: dict[ItemKey, _Drop],
    ) -> None:
        """Make a new body part unusable, so that what names it falls with it."""
        found = self._body_part_items.apply(
            FindBodyPartItemsRequest(
                request.world,
                request.candidate,
                frozenset(index for area, index in drops if area == "new_entities"),
            )
        ).data
        for index in sorted(found):
            key = ("new_entities", index)
            item_id = refs.entities[request.candidate.new_entities[index].local_ref]
            drops[key] = _Drop(DropCause.INVARIANT, InvariantCode.BODY_PART_ITEM)
            # Later duplicates were redirected to it, so they are unusable too.
            for reference in [r for r, found_id in refs.entities.items() if found_id == item_id]:
                refs.poisoned[reference] = key
                del refs.entities[reference]

    @staticmethod
    def _alias_updates(
        world: WorldState, redirected: RedirectedEntities
    ) -> tuple[StateOperation, ...]:
        """The aliases a redirect adds, kept even if every other update falls."""
        return tuple(
            UpdateEntity(
                replace(world.entity(entity_id), aliases=redirected.aliases[entity_id])
            )
            for entity_id in redirected.gained
        )

    def _build(
        self,
        request: ApproveWorldChangesRequest,
        refs: _References,
        built: "_Built",
        aliases: Mapping[StableId, tuple[str, ...]],
        conditions: ResolvedConditions,
        in_use: frozenset[StableId],
        kept_places: frozenset[int],
    ) -> None:
        """Turn every item into an operation; unresolvable ones are dropped."""
        candidate = request.candidate
        world = request.world
        entities = refs.entities
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if key in built.drops:
                continue
            built.item(key, refs, lambda index=index: CreateEntity(
                WorldEntity(
                    id=entities[item.local_ref],
                    kind=item.kind,
                    label=item.label,
                    description=item.description,
                    actor=(
                        ActorProfile(ActorRole.NEUTRAL)
                        if item.kind is EntityKind.CHARACTER
                        else None
                    ),
                    conditions=conditions.new_entities[index],
                    aliases=aliases.get(entities[item.local_ref], item.aliases),
                )
            ), item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

        for index, item in enumerate(candidate.entity_updates):
            def update(item=item, index=index) -> StateOperation:
                entity_id = refs.entity(item.handle)
                try:
                    current = world.entity(entity_id)
                except DomainError as error:
                    raise _UnknownReference(str(error)) from error
                if index in conditions.emptied:
                    raise ValidationError(
                        "Momentane Zustände werden nicht gespeichert",
                        code=InvariantCode.MOMENTARY_CONDITION,
                    )
                changes: dict[str, object] = {"conditions": conditions.updated[entity_id]}
                if entity_id in aliases:
                    changes["aliases"] = aliases[entity_id]
                return UpdateEntity(replace(current, **changes))

            built.item(
                ("entity_updates", index), refs, update, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.removed_links):
            def unlink(item=item, index=index) -> StateOperation:
                link_id = _resolve(item.handle, request.link_handles)
                if index in kept_places:
                    raise ValidationError(
                        "Ohne neuen Ort bleibt der bisherige",
                        code=InvariantCode.PLACE_WITHOUT_REPLACEMENT,
                        subject_id=link_id,
                    )
                return RemoveLink(link_id)

            built.item(
                ("removed_links", index),
                refs,
                unlink,
                item.evidence,
                unknown=InvariantCode.LINK_UNKNOWN,
            )

        for index, item in enumerate(candidate.added_links):
            key = ("added_links", index)

            def link(item=item, key=key) -> StateOperation:
                link_id = self._new_id()
                source = refs.entity(item.source_ref)
                target = refs.entity(item.target_ref)
                built.attempt(key, source, item.kind, target)
                return AddLink(
                    EntityLink(
                        id=link_id,
                        source_id=source,
                        target_id=target,
                        kind=item.kind,
                        quantity=item.quantity,
                        description=item.description,
                    )
                )

            built.item(key, refs, link, item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

        for index, item in enumerate(candidate.removed_facts):
            built.item(
                ("removed_facts", index),
                refs,
                lambda item=item: RemoveFact(_resolve(item.handle, request.fact_handles)),
                item.evidence,
                unknown=InvariantCode.FACT_UNKNOWN,
            )

        for index, item in enumerate(candidate.added_facts):
            def fact(item=item) -> StateOperation:
                if item.lifetime is CandidateLifetime.MOMENTARY:
                    raise ValidationError(
                        "Momentane Fakten werden nicht gespeichert",
                        code=InvariantCode.MOMENTARY_FACT,
                    )
                fact_id = self._new_id()
                subject = None if item.subject_ref is None else refs.entity(item.subject_ref)
                lifetime = (
                    FactLifetime.SCENE
                    if item.lifetime is CandidateLifetime.SCENE
                    else FactLifetime.PERMANENT
                )
                return AddFact(
                    Fact(
                        id=fact_id,
                        statement=item.statement,
                        subject_id=subject,
                        lifetime=lifetime,
                    )
                )

            built.item(
                ("added_facts", index), refs, fact, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.deactivated_entities):
            def deactivate(item=item) -> StateOperation:
                entity_id = _resolve(item.handle, request.entity_handles)
                if request.sequence is None or world.entity(entity_id).kind is not EntityKind.ITEM:
                    raise ValidationError(
                        "Nur Gegenstände können in einem Zug stillgelegt werden",
                        code=InvariantCode.DEACTIVATE_NOT_ALLOWED,
                        subject_id=entity_id,
                    )
                if entity_id in in_use:
                    raise ValidationError(
                        "Ein genutzter Gegenstand wird nicht stillgelegt",
                        code=InvariantCode.DEACTIVATION_IN_USE,
                        subject_id=entity_id,
                    )
                return DeactivateEntity(entity_id, request.sequence)

            built.item(
                ("deactivated_entities", index), refs, deactivate, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.scene):
            built.scene_item(("scene", index), refs, item.reference, item.evidence)

    # ----------------------------------------------------------------- units

    def _units(self, built: "_Built", world: WorldState) -> tuple[_Unit, ...]:
        """Group the items: a move is one unit, everything else stands alone.

        A move is a removed ``located_in`` link plus an added one for the same
        source; kept or dropped as a pair, so a failing new place leaves the
        old one in place. An item that is handed over or put down works the
        same way: its removed ``possesses`` (or ``located_in``) link and the
        added ``possesses`` or ``located_in`` link for the same item are a pair.
        """
        by_area: dict[str, list[_Item]] = {}
        for item in built.items:
            by_area.setdefault(item.key[0], []).append(item)
        world_links = {link.id: link for link in world.links}
        paired: set[ItemKey] = set()
        pairs: dict[ItemKey, ItemKey] = {}  # removal key -> addition key
        for removal in by_area.get("removed_links", []):
            old = world_links.get(removal.operation.link_id)
            if old is None or old.kind not in _PLACEMENT:
                continue
            thing = _thing(old.kind, old.source_id, old.target_id)
            for key, (source, kind, target) in built.attempts.items():
                if key in paired or kind not in _PLACEMENT:
                    continue
                if _thing(kind, source, target) != thing:
                    continue
                paired.add(key)
                pairs[removal.key] = key
                break
        additions = {item.key: item for item in by_area.get("added_links", [])}
        units: list[_Unit] = []
        for item in by_area.get("new_entities", []) + by_area.get("entity_updates", []):
            units.append(_Unit((item,)))
        for removal in by_area.get("removed_links", []):
            target = pairs.get(removal.key)
            if target is None:
                units.append(_Unit((removal,)))
            elif target in additions:
                units.append(_Unit((removal, additions[target])))
            else:
                # The new place could not even be built: the old one stays.
                built.drops[removal.key] = _Drop(DropCause.PAIR, dependency=target)
        for item in by_area.get("added_links", []):
            if item.key not in paired:
                units.append(_Unit((item,)))
        for item in by_area.get("removed_facts", []) + by_area.get("added_facts", []):
            units.append(_Unit((item,)))
        for item in by_area.get("deactivated_entities", []):
            units.append(_Unit((item,)))
        return tuple(units)

    # ------------------------------------------------------------------ fold

    def _fold(
        self,
        world: WorldState,
        units: tuple[_Unit, ...],
        scene: list[tuple[StableId, _Item]],
        build_drops: dict[ItemKey, _Drop],
        merged: frozenset[StableId],
    ) -> _Folded:
        """Apply the units in order to a working copy, dropping what fails.

        A conflict with another item of the same proposal drops both; the fold
        then starts over without them. Every restart drops at least one more
        item, so the loop is bounded by the number of units.

        What a redirect made identical is not a contradiction: of two equal
        links about a ``merged`` entity the first stays, and a ``merged`` place
        stands in the scene once.
        """
        hard = dict(build_drops)
        for _ in range(len(units) + 1):
            folded = self._attempt(world, units, scene, hard, merged)
            if folded.conflict is None:
                return folded
            hard.update(folded.conflict)
        raise AssertionError("fold did not converge")  # pragma: no cover

    def _attempt(
        self,
        world: WorldState,
        units: tuple[_Unit, ...],
        scene: list[tuple[StableId, _Item]],
        hard: dict[ItemKey, _Drop],
        merged: frozenset[StableId],
    ) -> _Folded:
        working = world
        applied: list[_Unit] = []
        drops = dict(hard)
        gone: dict[StableId, ItemKey] = {}

        def apply(current: WorldState, operation: StateOperation) -> WorldState:
            return current.apply_operation(operation)

        for unit in units:
            if any(item.key in hard for item in unit.items):
                continue
            blocked = next(
                (
                    (item, gone[need])
                    for item in unit.items
                    for need in item.needs
                    if need in gone
                ),
                None,
            )
            if blocked is not None:
                self._drop_unit(drops, unit, blocked[0], _Drop(DropCause.DEPENDENCY, dependency=blocked[1]))
                continue
            before = working
            try:
                for item in unit.items:
                    working = apply(working, item.operation)
            except DomainError as error:
                working = before
                failing = item
                code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
                partner = self._conflicting(unit, failing, error, applied, merged)
                if partner is not None:
                    other, other_item = partner
                    conflict: dict[ItemKey, _Drop] = {}
                    self._drop_unit(
                        conflict, unit, failing,
                        _Drop(DropCause.CONFLICT, code, dependency=other_item.key, reason=str(error)),
                    )
                    self._drop_unit(
                        conflict, other, other_item,
                        _Drop(DropCause.CONFLICT, code, dependency=failing.key, reason=str(error)),
                    )
                    return _Folded((), (), drops, conflict)
                self._drop_unit(
                    drops, unit, failing, _Drop(DropCause.INVARIANT, code, reason=str(error))
                )
                for item in unit.items:
                    if isinstance(item.operation, CreateEntity):
                        gone[item.operation.entity.id] = item.key
                continue
            applied.append(unit)

        kept: list[tuple[StableId, _Item]] = []
        for location_id, item in scene:
            if item.key in hard:
                continue
            missing = next((gone[need] for need in item.needs if need in gone), None)
            if missing is not None:
                drops[item.key] = _Drop(DropCause.DEPENDENCY, dependency=missing)
                continue
            if location_id in merged and any(location_id == other for other, _ in kept):
                continue
            kept.append((location_id, item))
        while kept:
            try:
                apply(working, SetSceneLocations(tuple(location for location, _ in kept)))
                break
            except DomainError as error:
                code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
                subject = getattr(error, "subject_id", None)
                failing = [pair for pair in kept if pair[0] == subject] or kept
                for _, item in failing:
                    drops[item.key] = _Drop(DropCause.INVARIANT, code, reason=str(error))
                kept = [pair for pair in kept if pair not in failing]
        return _Folded(tuple(applied), tuple(kept), drops, None)

    @staticmethod
    def _drop_unit(
        drops: dict[ItemKey, _Drop], unit: _Unit, failing: _Item, reason: _Drop
    ) -> None:
        """Drop a whole unit; the failing item gets ``reason``, the rest follow it."""
        drops[failing.key] = reason
        for item in unit.items:
            if item is not failing:
                drops[item.key] = _Drop(DropCause.PAIR, dependency=failing.key)

    @staticmethod
    def _conflicting(
        unit: _Unit,
        failing: _Item,
        error: DomainError,
        applied: list[_Unit],
        merged: frozenset[StableId],
    ) -> tuple[_Unit, _Item] | None:
        """The applied item of this proposal that a duplicate-place/owner clashes with."""
        code = getattr(error, "code", None)
        operation = failing.operation
        if code not in (
            InvariantCode.LOCATED_IN_DUPLICATE,
            InvariantCode.POSSESSES_DUPLICATE_OWNER,
        ) or not isinstance(operation, AddLink):
            return None
        link = operation.link

        def clashes(other: EntityLink) -> bool:
            if other.kind is not link.kind:
                return False
            ends = (link.source_id, link.target_id)
            if (other.source_id, other.target_id) == ends and not merged.isdisjoint(ends):
                return False
            if link.kind is RelationKind.LOCATED_IN:
                return other.source_id == link.source_id
            return other.target_id == link.target_id

        for other_unit in applied:
            for item in other_unit.items:
                other_op = item.operation
                if isinstance(other_op, AddLink) and clashes(other_op.link):
                    return other_unit, item
        return None

    @staticmethod
    def _scene_operation(folded: _Folded) -> ApprovedOperation | None:
        if not folded.scene:
            return None
        return ApprovedOperation(
            SetSceneLocations(tuple(location for location, _ in folded.scene)),
            folded.scene[0][1].evidence,
        )

    # ------------------------------------------------------------- reporting

    def _report_trimmed(
        self,
        request: ApproveWorldChangesRequest,
        parts: tuple[TrimmedHandles | TrimmedConditions, ...],
        drops: dict[ItemKey, _Drop],
    ) -> None:
        """One text-free event per kind of part removed from a kept item."""
        for part in parts:
            if (part.area, part.index) in drops:
                continue
            content = self._diagnostics.content(
                "approve_world_changes.trimmed",
                area=part.area,
                index=part.index,
                removed=part.names,
            )
            self._diagnostics.record(
                ProposalItemTrimmed(
                    proposal=request.origin,
                    area=part.area,
                    index=part.index,
                    code=part.code,
                    count=len(part.names),
                    content_id=content.content_id,
                )
            )

    def _report_drops(
        self,
        request: ApproveWorldChangesRequest,
        entities: dict[str, StableId],
        drops: dict[ItemKey, _Drop],
    ) -> None:
        """One text-free event per dropped item, its text in the content log."""
        if not drops:
            return
        candidate = request.candidate
        proposal = request.origin
        kinds = {entity.id: entity.kind for entity in request.world.entities}
        new_ids = set()
        for new in candidate.new_entities:
            known = entities.get(new.local_ref)
            if known is not None and known not in kinds:
                kinds[known] = new.kind
                new_ids.add(known)
        total = sum(len(getattr(candidate, area)) for area in _AREAS)
        for key in sorted(drops, key=lambda k: (_AREAS.index(k[0]), k[1])):
            area, index = key
            drop = drops[key]
            item = getattr(candidate, area)[index]
            details: dict[str, object] = {}
            if area == "new_entities":
                details["entity_kind"] = item.kind
            if area == "added_links":
                source = entities.get(item.source_ref)
                target = entities.get(item.target_ref)
                details = dict(
                    link_kind=item.kind,
                    source_kind=kinds.get(source),
                    target_kind=kinds.get(target),
                    source_new=None if source is None else source in new_ids,
                    target_new=None if target is None else target in new_ids,
                )
            content = self._diagnostics.content(
                "approve_world_changes.dropped",
                area=area,
                index=index,
                item=item,
                reason=drop.reason,
            )
            self._diagnostics.record(
                ProposalItemDropped(
                    proposal=proposal,
                    area=area,
                    index=index,
                    code=drop.code,
                    cause=drop.cause,
                    ref_shape=drop.ref_shape,
                    dependency=drop.dependency,
                    content_id=content.content_id,
                    **details,
                )
            )
        self._diagnostics.record(
            ProposalPartiallyApproved(
                proposal=proposal, approved=total - len(drops), dropped=len(drops)
            )
        )


class _Built:
    """The items that could be built, plus what could not."""

    def __init__(self, refs: _References, drops: dict[ItemKey, _Drop]) -> None:
        self._refs = refs
        self.drops = drops
        self.items: list[_Item] = []
        self.scene: list[tuple[StableId, _Item]] = []
        self.attempts: dict[ItemKey, tuple[StableId, RelationKind, StableId]] = {}

    def attempt(
        self, key: ItemKey, source: StableId, kind: RelationKind, target: StableId
    ) -> None:
        """Remember an added link by its ends, so a move or handover can be paired even if it fails."""
        self.attempts[key] = (source, kind, target)

    def item(self, key: ItemKey, refs, build, evidence, *, unknown: InvariantCode) -> None:
        refs.take_needs()
        try:
            operation = build()
        except _Unusable as error:
            self.drops[key] = _Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except _UnknownReference as error:
            self.drops[key] = _Drop(
                DropCause.UNKNOWN_REFERENCE, unknown, error.shape, reason=str(error)
            )
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self.drops[key] = _Drop(DropCause.INVARIANT, code, reason=str(error))
        else:
            self.items.append(_Item(key, operation, evidence, refs.take_needs()))

    def scene_item(self, key: ItemKey, refs, reference: str, evidence) -> None:
        refs.take_needs()
        try:
            location = refs.entity(reference)
        except _Unusable as error:
            self.drops[key] = _Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except _UnknownReference as error:
            self.drops[key] = _Drop(
                DropCause.UNKNOWN_REFERENCE,
                InvariantCode.ENTITY_UNKNOWN,
                error.shape,
                reason=str(error),
            )
        else:
            self.scene.append(
                (location, _Item(key, SetSceneLocations((location,)), evidence, refs.take_needs()))
            )


_PLACEMENT = (RelationKind.LOCATED_IN, RelationKind.POSSESSES)
"""Links that say where a thing is or who has it; changing one is a move."""


def _thing(kind: RelationKind, source: StableId, target: StableId) -> StableId:
    """The thing a placement link is about: the item for ``possesses``, else the source."""
    return target if kind is RelationKind.POSSESSES else source


def _resolve(reference: str, known: dict[str, StableId]) -> StableId:
    try:
        return known[reference]
    except KeyError as error:
        raise _UnknownReference(
            f"Unbekannte Referenz: {reference!r}", shape=ref_shape(reference)
        ) from error
