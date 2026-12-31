"""Apply the units of a proposal to a working copy (step 4 of the approval).

What violates an invariant is left out with everything that depends on it, two
contradicting items of the proposal both fall, and the scene facts and items a
change of scene ends are named. Nothing here writes state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause, DropCause
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    Drop,
    Item,
    ItemKey,
    SceneEntry,
    Unit,
)
from story_game.application.world_approval.find_equal_entry import (
    FindEqualEntry,
    FindEqualEntryRequest,
)
from story_game.application.world_approval.keep_item_in_use import (
    KeepItemInUse,
    KeepItemInUseRequest,
)
from story_game.application.world_approval.place_new_items import (
    PlaceNewItems,
    PlaceNewItemsRequest,
)
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.application.world_approval.scene_item_expiry import (
    SceneItemExpiryPolicy,
    SceneItemExpiryRequest,
)
from story_game.application.world_approval.scene_fact_expiry import (
    SceneFactExpiryPolicy,
    SceneFactExpiryRequest,
)
from story_game.domain import (
    AddFact,
    AddLink,
    CreateEntity,
    DeactivateEntity,
    DeactivateFact,
    DomainError,
    EntityKind,
    EntityLink,
    InactiveReason,
    InvariantCode,
    RelationKind,
    RemoveFact,
    SetSceneLocations,
    StableId,
    StateOperation,
    StorySequence,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ApplyChangesRequest:
    previous_world: WorldState
    """The world before the proposal; its scene facts may expire."""
    world: WorldState
    """The world the units are applied to; already holds ``kept``."""
    kept: tuple[StateOperation, ...]
    """Operations applied before the units, approved whatever else falls."""
    units: tuple[Unit, ...]
    scene: tuple[SceneEntry, ...]
    drops: Mapping[ItemKey, Drop]
    merged: frozenset[StableId] = frozenset()
    """Targets of redirects; such a place stands in the scene once."""
    sequence: StorySequence | None = None


@dataclass(frozen=True, slots=True)
class AppliedChanges:
    operations: tuple[ApprovedOperation, ...]
    """In application order: ``kept``, the units, the scene."""
    expired: tuple[DeactivateFact | DeactivateEntity, ...]
    drops: Mapping[ItemKey, Drop]
    """The request's drops plus what did not apply."""
    world: WorldState
    """With the units applied; the expired facts and items still count."""
    facts: Mapping[int, StableId] = field(default_factory=dict)
    """Which fact an ``added_facts`` item became, by its position; for a
    duplicate the one already there. A dropped item has none."""
    cleaned: tuple[CleanedItem, ...] = ()
    """The new items that were given a place."""
    restated: frozenset[StableId] = frozenset()
    """Active facts and links the proposal names once more."""


@dataclass(frozen=True, slots=True)
class _Folded:
    units: tuple[Unit, ...]
    scene: tuple[SceneEntry, ...]
    drops: dict[ItemKey, Drop]
    conflict: dict[ItemKey, Drop] | None
    world: WorldState | None = None
    """With every unit applied."""
    restated: frozenset[StableId] = frozenset()
    """Active facts and links the proposal names once more."""
    facts: Mapping[int, StableId] = field(default_factory=dict)


class ApplyChanges:
    """Apply the units in order, then the scene.

    A conflict with another item of the same proposal drops both; the fold then
    starts over without them. Every restart drops at least one more item, so the
    loop is bounded by the number of units.

    A link or fact equal to an active one is left out (``FindEqualEntry``), so
    what a redirect made identical stays once and is no contradiction. A scene
    fact the turn still states does not expire (``SceneFactExpiryPolicy``).
    Without a sequence nothing expires. Either rule is skipped with ``None``.
    """

    def __init__(
        self,
        equal_entry: FindEqualEntry | None,
        scene_fact_expiry: SceneFactExpiryPolicy | None,
        place_new_items: PlaceNewItems | None,
        scene_item_expiry: SceneItemExpiryPolicy | None,
        item_in_use: KeepItemInUse | None,
    ) -> None:
        self._equal_entry = equal_entry
        self._scene_fact_expiry = scene_fact_expiry
        self._place_new_items = place_new_items
        self._scene_item_expiry = scene_item_expiry
        self._item_in_use = item_in_use

    def apply(self, request: ApplyChangesRequest) -> Success[AppliedChanges]:
        folded = self._fold(request)
        operations = [ApprovedOperation(operation, None) for operation in request.kept]
        for unit in folded.units:
            operations += [
                ApprovedOperation(operation, _evidence(unit))
                for operation in unit.replaced
            ]
            operations += [
                ApprovedOperation(item.operation, item.evidence) for item in unit.items
            ]
        placed, cleaned = self._place(request, folded)
        operations += placed
        if folded.scene:
            operations.append(
                ApprovedOperation(
                    SetSceneLocations(tuple(e.location_id for e in folded.scene)),
                    folded.scene[0].item.evidence,
                )
            )
        expired: tuple[DeactivateFact | DeactivateEntity, ...] = self._expired_facts(
            request, operations, folded
        )
        expired += self._left_items(request, placed, folded)
        assert folded.world is not None  # only a conflicting fold has none
        return Success(
            AppliedChanges(
                tuple(operations),
                expired,
                folded.drops,
                folded.world,
                folded.facts,
                cleaned,
                folded.restated,
            )
        )

    def _left_items(
        self,
        request: ApplyChangesRequest,
        placed: list[ApprovedOperation],
        folded: _Folded,
    ) -> tuple[DeactivateEntity, ...]:
        """Deactivations for the items the policy names."""
        world = folded.world
        if self._scene_item_expiry is None or request.sequence is None or world is None:
            return ()
        for approved in placed:
            world = world.apply_operation(approved.operation)
        named = self._scene_item_expiry.apply(
            SceneItemExpiryRequest(
                request.previous_world,
                world,
                tuple(entry.location_id for entry in folded.scene),
            )
        ).data
        return tuple(DeactivateEntity(item, request.sequence, InactiveReason.LEFT)
            for item in named)

    def _place(
        self, request: ApplyChangesRequest, folded: _Folded
    ) -> tuple[list[ApprovedOperation], tuple[CleanedItem, ...]]:
        """A place for every new item that has no whereabouts."""
        world = folded.world
        if self._place_new_items is None or world is None:
            return [], ()
        created = {
            item.operation.entity.id: item
            for unit in folded.units
            for item in unit.items
            if isinstance(item.operation, CreateEntity)
            and item.operation.entity.kind is EntityKind.ITEM
        }
        place = (
            folded.scene[0].location_id
            if folded.scene
            else request.previous_world.primary_scene_location()
        )
        links = self._place_new_items.apply(
            PlaceNewItemsRequest(world, tuple(created), place)
        ).data
        return (
            [
                ApprovedOperation(link, created[link.link.source_id].evidence)
                for link in links
            ],
            tuple(
                CleanedItem(
                    created[link.link.source_id].key,
                    CleanCause.PLACED_IN_SCENE,
                    (world.entity(link.link.target_id).label,),
                )
                for link in links
            ),
        )

    def _expired_facts(
        self,
        request: ApplyChangesRequest,
        operations: list[ApprovedOperation],
        folded: _Folded,
    ) -> tuple[DeactivateFact, ...]:
        """Deactivations for the facts the policy names and the turn still holds."""
        if self._scene_fact_expiry is None or request.sequence is None:
            return ()
        named = self._scene_fact_expiry.apply(
            SceneFactExpiryRequest(
                request.previous_world,
                tuple(entry.location_id for entry in folded.scene),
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
            if fact_id not in removed and fact_id not in folded.restated
        )

    def _fold(self, request: ApplyChangesRequest) -> _Folded:
        hard = dict(request.drops)
        for _ in range(len(request.units) + 1):
            folded = self._attempt(request, hard)
            if folded.conflict is None:
                return folded
            hard.update(folded.conflict)
        raise AssertionError("fold did not converge")  # pragma: no cover

    def _attempt(
        self, request: ApplyChangesRequest, hard: dict[ItemKey, Drop]
    ) -> _Folded:
        working = request.world
        applied: list[Unit] = []
        drops = dict(hard)
        gone: dict[StableId, ItemKey] = {}
        restated: set[StableId] = set()
        facts: dict[int, StableId] = {}

        for unit in request.units:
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
                _drop_unit(
                    drops, unit, blocked[0],
                    Drop(DropCause.DEPENDENCY, dependency=blocked[1]),
                )
                continue
            if self._in_use(unit, applied):
                _drop_unit(drops, unit, unit.items[0], Drop(DropCause.STILL_IN_USE))
                continue
            before = working
            added: list[Item] = []
            try:
                for operation in unit.replaced:
                    working = working.apply_operation(operation)
                for item in unit.items:
                    equal = self._equal(working, item.operation)
                    if equal is not None:
                        drops[item.key] = Drop(DropCause.DUPLICATE)
                        restated.add(equal)
                        if isinstance(item.operation, AddFact):
                            facts[item.key[1]] = equal
                        continue
                    working = working.apply_operation(item.operation)
                    added.append(item)
                    if isinstance(item.operation, AddFact):
                        facts[item.key[1]] = item.operation.fact.id
            except DomainError as error:
                working = before
                # A replaced link is stored, so only an item can fail.
                failing = item
                code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
                partner = _conflicting(failing, error, applied)
                if partner is not None:
                    other, other_item = partner
                    conflict: dict[ItemKey, Drop] = {}
                    _drop_unit(
                        conflict, unit, failing,
                        Drop(DropCause.CONFLICT, code, dependency=other_item.key, reason=str(error)),
                    )
                    _drop_unit(
                        conflict, other, other_item,
                        Drop(DropCause.CONFLICT, code, dependency=failing.key, reason=str(error)),
                    )
                    return _Folded((), (), drops, conflict)
                _drop_unit(
                    drops, unit, failing, Drop(DropCause.INVARIANT, code, reason=str(error))
                )
                for item in unit.items:
                    if isinstance(item.operation, CreateEntity):
                        gone[item.operation.entity.id] = item.key
                continue
            if added or unit.replaced:
                applied.append(Unit(tuple(added), unit.replaced))

        kept = _apply_scene(working, request, hard, gone, drops)
        return _Folded(
            tuple(applied), kept, drops, None, working, frozenset(restated), facts
        )

    def _in_use(self, unit: Unit, applied: list[Unit]) -> bool:
        """Whether ``unit`` deactivates an item the applied ones store something about."""
        if self._item_in_use is None:
            return False
        stored = tuple(item.operation for other in applied for item in other.items)
        return any(
            self._item_in_use.apply(
                KeepItemInUseRequest(item.operation.entity_id, stored)
            ).data
            for item in unit.items
            if isinstance(item.operation, DeactivateEntity)
        )

    def _equal(self, world: WorldState, operation: StateOperation) -> StableId | None:
        if self._equal_entry is None:
            return None
        return self._equal_entry.apply(FindEqualEntryRequest(world, operation)).data


def _evidence(unit: Unit) -> str | None:
    """The quote for what a unit replaces: that of its new link."""
    return unit.items[-1].evidence if unit.items else None


def _apply_scene(
    working: WorldState,
    request: ApplyChangesRequest,
    hard: Mapping[ItemKey, Drop],
    gone: Mapping[StableId, ItemKey],
    drops: dict[ItemKey, Drop],
) -> tuple[SceneEntry, ...]:
    """The scene entries that hold; the others go to ``drops``."""
    kept: list[SceneEntry] = []
    for entry in request.scene:
        item = entry.item
        if item.key in hard:
            continue
        missing = next((gone[need] for need in item.needs if need in gone), None)
        if missing is not None:
            drops[item.key] = Drop(DropCause.DEPENDENCY, dependency=missing)
            continue
        if entry.location_id in request.merged and any(
            entry.location_id == other.location_id for other in kept
        ):
            continue
        kept.append(entry)
    while kept:
        try:
            working.apply_operation(
                SetSceneLocations(tuple(e.location_id for e in kept))
            )
            break
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            subject = getattr(error, "subject_id", None)
            failing = [e for e in kept if e.location_id == subject] or kept
            for entry in failing:
                drops[entry.item.key] = Drop(DropCause.INVARIANT, code, reason=str(error))
            kept = [e for e in kept if e not in failing]
    return tuple(kept)


def _drop_unit(
    drops: dict[ItemKey, Drop], unit: Unit, failing: Item, reason: Drop
) -> None:
    """Drop a whole unit; the failing item gets ``reason``, the rest follow it."""
    drops[failing.key] = reason
    for item in unit.items:
        if item is not failing:
            drops[item.key] = Drop(DropCause.PAIR, dependency=failing.key)


def _conflicting(
    failing: Item, error: DomainError, applied: list[Unit]
) -> tuple[Unit, Item] | None:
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


__all__ = ["AppliedChanges", "ApplyChanges", "ApplyChangesRequest"]
