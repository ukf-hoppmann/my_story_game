"""Turn one untrusted turn proposal into an approved change set, item by item."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    DropCause,
    ProposalItemDropped,
    ProposalApproved,
    ProposalPartiallyApproved,
    ProposalRejected,
    RefShape,
    ref_shape,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
)
from story_game.application.proposal_trace import trace_proposal
from story_game.application.proposals import (
    ProposalEvidence,
    ProposedChange,
    ProposedChangeSet,
)
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    ApprovedChangeSet,
    Condition,
    CreateEntity,
    DomainError,
    EntityKind,
    EntityLink,
    Fact,
    GameState,
    InvariantCode,
    RelationKind,
    RemoveFact,
    RemoveLink,
    SetSceneLocations,
    StableId,
    StateOperation,
    UpdateEntity,
    Visibility,
    WorldEntity,
)


@dataclass(frozen=True, slots=True)
class ApprovedTurnChanges:
    """What may be committed, plus the untrusted proposal it came from.

    The proposal travels along so the model's own justifications stay readable
    — otherwise asking for them would cost output tokens for data nobody can
    see. It is never persisted.
    """

    approved: ApprovedChangeSet
    proposed: ProposedChangeSet


@dataclass(frozen=True, slots=True)
class ApproveStoryTurnChangesRequest:
    game_state: GameState
    extracted: ExtractedTurnChanges


_JustifiedOperation = tuple[StateOperation, "str | None"]
"""One approved operation together with the quote the model offered for it."""


ItemKey = tuple[str, int]
"""Area and position of one proposal item, e.g. ``("added_links", 2)``."""

_AREAS = (
    "new_entities",
    "entity_updates",
    "removed_links",
    "added_links",
    "removed_facts",
    "added_facts",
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


class ApproveStoryTurnChanges:
    """Resolve and approve a turn proposal item by item.

    This is the single funnel every extraction variant has to pass, so later
    specialised calls can reuse it unchanged. An item that cannot be resolved
    or violates a Domain invariant is dropped with everything that depends on
    it; the rest is approved. Nothing here writes state: the approved set is
    handed on and only committed elsewhere.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics

    def apply(
        self, request: ApproveStoryTurnChangesRequest
    ) -> OperationResult[ApprovedTurnChanges, StoryTurnError]:
        state = request.game_state
        candidate = request.extracted.candidate
        projection = request.extracted.projection
        self._diagnostics.trace(
            "approve_story_turn_changes.candidate",
            content=self._diagnostics.content(
                "approve_story_turn_changes.candidate", candidate=candidate
            ),
        )
        trace_proposal(self._diagnostics, candidate, projection, state.world.entities)

        drops: dict[ItemKey, _Drop] = {}
        references, entity_ids = self._entity_references(candidate, projection, drops)
        built = _Built(references, drops)
        self._build(candidate, projection, state, references, built)
        units = self._units(built, state)

        folded = self._fold(state, units, built.scene, drops)
        scene_ops = self._scene_operation(folded)
        steps = [(item, item.operation) for unit in folded.units for item in unit.items]
        operations: list[_JustifiedOperation] = [
            (operation, item.evidence) for item, operation in steps
        ]
        if scene_ops is not None:
            operations.append(scene_ops)

        self._report_drops(candidate, state, entity_ids, folded.drops)
        total = sum(len(getattr(candidate, area)) for area in _AREAS)
        self._diagnostics.record(
            ProposalApproved(approved=total - len(folded.drops), dropped=len(folded.drops))
        )

        proposed = ProposedChangeSet(
            id=self._new_id(),
            base_revision=state.revision,
            changes=tuple(
                ProposedChange(
                    id=self._new_id(),
                    operation=operation,
                    evidence=ProposalEvidence(
                        source="turn_extraction", excerpt=evidence
                    ),
                    visibility=Visibility.public(),
                )
                for operation, evidence in operations
            ),
        )
        approved = ApprovedChangeSet(
            proposal_id=proposed.id,
            base_revision=proposed.base_revision,
            changes=tuple(change.operation for change in proposed.changes),
        )
        try:
            state.apply(approved)
        except DomainError as error:  # pragma: no cover - the fold validated it
            self._diagnostics.record(
                ProposalRejected(
                    reason=str(error),
                    code=getattr(error, "code", InvariantCode.UNCLASSIFIED),
                )
            )
            return Failure(StoryTurnError(StoryTurnErrorKind.DOMAIN_REJECTION, str(error)))
        self._diagnostics.trace(
            "approve_story_turn_changes.approved",
            content=self._diagnostics.content(
                "approve_story_turn_changes.approved", approved=approved
            ),
        )
        return Success(ApprovedTurnChanges(approved, proposed))

    # ------------------------------------------------------------ references

    def _entity_references(
        self, candidate, projection, drops: dict[ItemKey, _Drop]
    ) -> tuple[_References, dict[str, StableId]]:
        """Map every usable entity reference of this turn to a stable ID.

        A local reference that shadows a handle or is used twice is unusable:
        every entity item with it is dropped, and so is everything naming it.
        """
        counts: dict[str, int] = {}
        for item in candidate.new_entities:
            counts[item.local_ref] = counts.get(item.local_ref, 0) + 1
        known = dict(projection.entity_handles)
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
        return _References(entities, poisoned, new_entities), entities

    def _build(self, candidate, projection, state, refs: _References, built) -> None:
        """Turn every item into an operation; unresolvable ones are dropped."""
        entities = refs.entities
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if key in built.drops:
                continue
            built.item(key, refs, lambda: CreateEntity(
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
                    conditions=tuple(
                        Condition(condition.name, condition.description)
                        for condition in item.conditions
                    ),
                    aliases=item.aliases,
                )
            ), item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

        for index, item in enumerate(candidate.entity_updates):
            def update(item=item) -> StateOperation:
                entity_id = refs.entity(item.handle)
                try:
                    current = state.world.entity(entity_id)
                except DomainError as error:
                    raise _UnknownReference(str(error)) from error
                changes: dict[str, object] = {}
                if item.description is not None:
                    changes["description"] = item.description
                if item.conditions is not None:
                    changes["conditions"] = tuple(
                        Condition(condition.name, condition.description)
                        for condition in item.conditions
                    )
                if item.aliases is not None:
                    changes["aliases"] = item.aliases
                return UpdateEntity(replace(current, **changes))

            built.item(
                ("entity_updates", index), refs, update, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.removed_links):
            built.item(
                ("removed_links", index),
                refs,
                lambda item=item: RemoveLink(_resolve(item.handle, projection.link_handles)),
                item.evidence,
                unknown=InvariantCode.LINK_UNKNOWN,
            )

        for index, item in enumerate(candidate.added_links):
            key = ("added_links", index)

            def link(item=item, key=key) -> StateOperation:
                link_id = self._new_id()
                source = refs.entity(item.source_ref)
                target = refs.entity(item.target_ref)
                built.attempt(key, source, item.kind)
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
                lambda item=item: RemoveFact(_resolve(item.handle, projection.fact_handles)),
                item.evidence,
                unknown=InvariantCode.FACT_UNKNOWN,
            )

        for index, item in enumerate(candidate.added_facts):
            def fact(item=item) -> StateOperation:
                fact_id = self._new_id()
                subject = None if item.subject_ref is None else refs.entity(item.subject_ref)
                return AddFact(Fact(id=fact_id, statement=item.statement, subject_id=subject))

            built.item(
                ("added_facts", index), refs, fact, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.scene):
            built.scene_item(("scene", index), refs, item.reference, item.evidence)

    # ----------------------------------------------------------------- units

    def _units(self, built: "_Built", state: GameState) -> tuple[_Unit, ...]:
        """Group the items: a move is one unit, everything else stands alone.

        A move is a removed ``located_in`` link plus an added one for the same
        source; kept or dropped as a pair, so a failing new place leaves the
        old one in place.
        """
        by_area: dict[str, list[_Item]] = {}
        for item in built.items:
            by_area.setdefault(item.key[0], []).append(item)
        world_links = {link.id: link for link in state.world.links}
        paired: set[ItemKey] = set()
        pairs: dict[ItemKey, ItemKey] = {}  # removal key -> addition key
        for removal in by_area.get("removed_links", []):
            old = world_links.get(removal.operation.link_id)
            if old is None or old.kind is not RelationKind.LOCATED_IN:
                continue
            for key, (source, kind) in built.attempts.items():
                if key in paired or kind is not RelationKind.LOCATED_IN or source != old.source_id:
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
        return tuple(units)

    # ------------------------------------------------------------------ fold

    def _fold(
        self,
        state: GameState,
        units: tuple[_Unit, ...],
        scene: list[tuple[StableId, _Item]],
        build_drops: dict[ItemKey, _Drop],
    ) -> _Folded:
        """Apply the units in order to a working copy, dropping what fails.

        A conflict with another item of the same proposal drops both; the fold
        then starts over without them. Every restart drops at least one more
        item, so the loop is bounded by the number of units.
        """
        hard = dict(build_drops)
        for _ in range(len(units) + 1):
            folded = self._attempt(state, units, scene, hard)
            if folded.conflict is None:
                return folded
            hard.update(folded.conflict)
        raise AssertionError("fold did not converge")  # pragma: no cover

    def _attempt(
        self,
        state: GameState,
        units: tuple[_Unit, ...],
        scene: list[tuple[StableId, _Item]],
        hard: dict[ItemKey, _Drop],
    ) -> _Folded:
        proof = StableId.new()
        working = state
        applied: list[_Unit] = []
        drops = dict(hard)
        gone: dict[StableId, ItemKey] = {}

        def apply(current: GameState, operation: StateOperation) -> GameState:
            return current.apply(
                ApprovedChangeSet(proof, current.revision, (operation,))
            )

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
                partner = self._conflicting(unit, failing, error, applied)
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
        unit: _Unit, failing: _Item, error: DomainError, applied: list[_Unit]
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
    def _scene_operation(folded: _Folded) -> _JustifiedOperation | None:
        if not folded.scene:
            return None
        return (
            SetSceneLocations(tuple(location for location, _ in folded.scene)),
            folded.scene[0][1].evidence,
        )

    # ------------------------------------------------------------- reporting

    def _report_drops(
        self,
        candidate,
        state: GameState,
        entities: dict[str, StableId],
        drops: dict[ItemKey, _Drop],
    ) -> None:
        """One text-free event per dropped item, its text in the content log."""
        if not drops:
            return
        kinds = {entity.id: entity.kind for entity in state.world.entities}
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
                "approve_story_turn_changes.dropped",
                area=area,
                index=index,
                item=item,
                reason=drop.reason,
            )
            self._diagnostics.record(
                ProposalItemDropped(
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
            ProposalPartiallyApproved(approved=total - len(drops), dropped=len(drops))
        )


class _Built:
    """The items that could be built, plus what could not."""

    def __init__(self, refs: _References, drops: dict[ItemKey, _Drop]) -> None:
        self._refs = refs
        self.drops = drops
        self.items: list[_Item] = []
        self.scene: list[tuple[StableId, _Item]] = []
        self.attempts: dict[ItemKey, tuple[StableId, RelationKind]] = {}

    def attempt(self, key: ItemKey, source: StableId, kind: RelationKind) -> None:
        """Remember an added link by source, so a move can be paired even if it fails."""
        self.attempts[key] = (source, kind)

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


def _resolve(reference: str, known: dict[str, StableId]) -> StableId:
    try:
        return known[reference]
    except KeyError as error:
        raise _UnknownReference(
            f"Unbekannte Referenz: {reference!r}", shape=ref_shape(reference)
        ) from error
