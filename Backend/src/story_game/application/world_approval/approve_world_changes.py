"""Approve one untrusted candidate of world changes item by item.

This is the shared funnel behind every turn extraction variant and the initial
extraction at game start: it resolves handles and local references, builds the
state operations, drops what cannot be resolved or violates a Domain invariant
(with everything that depends on it) and hands back the rest. A change of scene
also deactivates the scene facts the expiry policy names. Nothing here writes
state.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, Mapping

from story_game.application.world_approval.approval_data import (
    ApprovedWorldChanges,
    ApproveWorldChangesRequest,
    Drop,
    Item,
    ItemKey,
    SceneEntry,
    Unit,
)
from story_game.application.world_approval.references import (
    References,
    UnknownReference,
    UnusableReference,
    resolve,
)
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
    ApplyConditionChangesRequest,
    ChangedConditions,
)
from story_game.application.world_approval.check_item_deactivations import (
    CheckItemDeactivations,
    CheckItemDeactivationsRequest,
)
from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    CleanCause,
    DiagnosticsLog,
    DropCause,
    NullDiagnosticsLog,
    ref_shape,
)
from story_game.application.world_approval.fill_character_profile import (
    FillCharacterProfile,
    FillCharacterProfileRequest,
)
from story_game.application.world_approval.find_body_part_items import (
    FindBodyPartItems,
    FindBodyPartItemsRequest,
)
from story_game.application.world_approval.apply_changes import (
    ApplyChanges,
    ApplyChangesRequest,
)
from story_game.application.world_approval.find_equal_entry import FindEqualEntry
from story_game.application.world_approval.follow_scene import FollowScene, FollowSceneRequest
from story_game.application.world_approval.keep_last_location import (
    KeepLastLocation,
    KeepLastLocationRequest,
)
from story_game.application.llm import (
    CandidateLifetime,
    CandidateProfile,
    TurnChangeCandidate,
)
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectDuplicateEntities,
    RedirectDuplicateEntitiesRequest,
    RedirectedEntities,
)
from story_game.application.world_approval.replace_text_handles import (
    ReplacedTexts,
    ReplaceTextHandles,
    ReplaceTextHandlesRequest,
)
from story_game.application.world_approval.report_changes import (
    ReportChanges,
    ReportChangesRequest,
)
from story_game.application.world_approval.report_cleaned_items import (
    CleanedItem,
    ReportCleanedItems,
)
from story_game.application.world_approval.scene_fact_expiry import SceneFactExpiryPolicy
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    CharacterProfile,
    CreateEntity,
    DeactivateEntity,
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
    UpdateEntity,
    ValidationError,
    WorldEntity,
    WorldState,
)


class ApproveWorldChanges:
    """Resolve and approve a candidate of world changes item by item.

    A new entity that already exists, recognised by its name or its ``same_as``,
    is not created; what refers to it points at the existing one
    (``RedirectDuplicateEntities``). Conditions are added and ended one by one,
    momentary ones are not stored (``ApplyConditionChanges``), and the
    description of an existing entity never changes. A profile only fills the
    empty fields of a character (``FillCharacterProfile``), also when a
    redirected duplicate brings it; a description proposed for a character is
    not stored. Fixed rules without a
    model drop or clean what is certainly wrong, in this order: handles in
    texts (``ReplaceTextHandles``), body parts proposed as items
    (``FindBodyPartItems``), deactivating an item that is still used
    (``CheckItemDeactivations``; a valid one no longer counts for the
    redirect), items the model itself calls no thing of their own (after the
    redirect, which saves those that exist), removing a being's place without a
    new one (it follows a scene that moved, ``FollowScene``, else
    ``KeepLastLocation``) and repeating what holds (``FindEqualEntry``). An
    item that cannot be resolved or violates a Domain invariant is dropped with
    everything that depends on it; the rest is approved. There is no
    threshold, so even an almost entirely invalid candidate yields a result.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        redirect_duplicates: RedirectDuplicateEntities = RedirectDuplicateEntities(),
        scene_fact_expiry: SceneFactExpiryPolicy = SceneFactExpiryPolicy(),
        condition_changes: ApplyConditionChanges = ApplyConditionChanges(),
        text_handles: ReplaceTextHandles = ReplaceTextHandles(),
        body_parts: FindBodyPartItems = FindBodyPartItems(),
        deactivations: CheckItemDeactivations = CheckItemDeactivations(),
        follow_scene: FollowScene = FollowScene(),
        last_location: KeepLastLocation = KeepLastLocation(),
        equal_entry: FindEqualEntry = FindEqualEntry(),
        fill_profile: FillCharacterProfile = FillCharacterProfile(),
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics
        self._redirect_duplicates = redirect_duplicates
        self._condition_changes = condition_changes
        self._text_handles = text_handles
        self._body_parts = body_parts
        self._deactivations = deactivations
        self._follow_scene = follow_scene
        self._last_location = last_location
        self._fill_profile = fill_profile
        self._apply_changes = ApplyChanges(equal_entry, scene_fact_expiry)
        self._report_changes = ReportChanges(
            diagnostics, ReportCleanedItems(diagnostics)
        )

    def apply(
        self, request: ApproveWorldChangesRequest
    ) -> Success[ApprovedWorldChanges]:
        world = request.world
        # Before anything compares a text: no handle of this call stays in one.
        replaced = self._replace_handles(request)
        request = replace(request, candidate=replaced.candidate)
        drops: dict[ItemKey, Drop] = {}
        references = self._entity_references(request, drops)
        used_up = self._used_up_items(request, drops)
        redirected = self._redirect(request, references, drops, used_up)
        self._drop_no_things(request.candidate, references, drops)
        entity_ids = references.entities
        # Needs the redirects: a "new" scene may be the place that was left.
        followed = self._follow_scene.apply(
            FollowSceneRequest(
                world, request.candidate, entity_ids, request.link_handles
            )
        ).data
        request = replace(request, candidate=followed.candidate)
        candidate = request.candidate
        built = _Built(references, drops)
        built.cleaned.extend(replaced.cleaned)
        built.cleaned.extend(
            CleanedItem(("removed_links", index), CleanCause.FOLLOWED_SCENE, (followed.place,))
            for index in followed.followed
        )
        profiles = self._redirected_profiles(candidate, redirected)
        kept = self._redirect_updates(world, redirected, profiles)
        for operation in kept:
            world = world.apply_operation(operation)
        self._build(request, world, references, built, redirected.aliases, profiles)
        units = self._units(built, world)

        merged = frozenset(
            entity_ids[candidate.new_entities[redirect.index].local_ref]
            for redirect in redirected.redirects
        )
        applied = self._apply_changes.apply(
            ApplyChangesRequest(
                request.world,
                world,
                kept,
                units,
                tuple(built.scene),
                drops,
                merged,
                request.sequence,
            )
        ).data

        dropped = self._report_changes.apply(
            ReportChangesRequest(
                request.origin,
                request.world,
                request.candidate,
                entity_ids,
                applied.drops,
                tuple(built.cleaned),
            )
        ).data
        return Success(
            ApprovedWorldChanges(applied.operations, dropped, applied.expired)
        )

    def _replace_handles(self, request: ApproveWorldChangesRequest) -> ReplacedTexts:
        known = {entity.id: entity for entity in request.world.entities}
        entities = {
            handle: known[entity_id]
            for handle, entity_id in request.entity_handles.items()
            if entity_id in known
        }
        return self._text_handles.apply(
            ReplaceTextHandlesRequest(
                request.candidate,
                entities,
                frozenset((*request.link_handles, *request.fact_handles)),
            )
        ).data

    # ------------------------------------------------------------ references

    def _entity_references(
        self, request: ApproveWorldChangesRequest, drops: dict[ItemKey, Drop]
    ) -> References:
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
        body_parts = self._body_parts.apply(
            FindBodyPartItemsRequest(request.world, candidate)
        ).data
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if item.local_ref in known or counts[item.local_ref] > 1:
                poisoned.setdefault(item.local_ref, key)
                drops[key] = Drop(
                    DropCause.INVARIANT,
                    code=InvariantCode.DUPLICATE_ID,
                    ref_shape=ref_shape(item.local_ref),
                    reason=f"Die lokale Referenz {item.local_ref!r} ist bereits vergeben.",
                )
                continue
            if index in body_parts:
                poisoned.setdefault(item.local_ref, key)
                drops[key] = Drop(DropCause.BODY_PART)
                continue
            entities[item.local_ref] = self._new_id()
            new_entities[entities[item.local_ref]] = key
        for reference in poisoned:
            entities.pop(reference, None)
        return References(entities, poisoned, new_entities)

    def _used_up_items(
        self, request: ApproveWorldChangesRequest, drops: dict[ItemKey, Drop]
    ) -> frozenset[StableId]:
        """The items whose deactivation holds; one still in use is dropped."""
        checked = self._deactivations.apply(
            CheckItemDeactivationsRequest(
                request.world,
                request.candidate,
                request.entity_handles,
                request.sequence,
            )
        ).data
        for index in checked.still_in_use:
            drops["deactivated_entities", index] = Drop(DropCause.STILL_IN_USE)
        return checked.used_up

    def _redirect(
        self,
        request: ApproveWorldChangesRequest,
        refs: References,
        drops: dict[ItemKey, Drop],
        used_up: frozenset[StableId],
    ) -> RedirectedEntities:
        """Point duplicates at their target; each counts as a dropped item."""
        found = self._redirect_duplicates.apply(
            RedirectDuplicateEntitiesRequest(
                request.world,
                request.candidate,
                refs.entities,
                request.entity_handles,
                used_up,
            )
        ).data
        refs.entities = dict(found.entity_ids)
        for redirect in found.redirects:
            target = redirect.target_index
            drops["new_entities", redirect.index] = Drop(
                redirect.cause,
                dependency=None if target is None else ("new_entities", target),
            )
        return found

    @staticmethod
    def _drop_no_things(
        candidate: TurnChangeCandidate, refs: References, drops: dict[ItemKey, Drop]
    ) -> None:
        """Drop the items the model calls no thing, unless they were redirected."""
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if item.is_no_thing and key not in drops:
                drops[key] = Drop(DropCause.NOT_A_THING)
                refs.poisoned.setdefault(item.local_ref, key)
                refs.entities.pop(item.local_ref, None)

    @staticmethod
    def _redirected_profiles(
        candidate: TurnChangeCandidate, redirected: RedirectedEntities
    ) -> dict[StableId, list[CandidateProfile]]:
        """The profiles redirected duplicates bring along, by their target."""
        profiles: dict[StableId, list[CandidateProfile]] = {}
        for redirect in redirected.redirects:
            item = candidate.new_entities[redirect.index]
            if item.profile is not None:
                target = redirected.entity_ids[item.local_ref]
                profiles.setdefault(target, []).append(item.profile)
        return profiles

    def _redirect_updates(
        self,
        world: WorldState,
        redirected: RedirectedEntities,
        profiles: Mapping[StableId, list[CandidateProfile]],
    ) -> tuple[StateOperation, ...]:
        """What redirects add to existing entities (aliases, empty profile
        fields), kept even if every other update falls."""
        updates: list[StateOperation] = []
        for entity in world.entities:
            changed = entity
            if entity.id in redirected.gained:
                changed = replace(changed, aliases=redirected.aliases[entity.id])
            if entity.kind is EntityKind.CHARACTER:
                changed = replace(
                    changed,
                    profile=self._filled(entity.profile, profiles.get(entity.id, ())),
                )
            if changed != entity:
                updates.append(UpdateEntity(changed))
        return tuple(updates)

    def _filled(self, profile: CharacterProfile, proposed) -> CharacterProfile:
        """``profile`` with its empty fields filled; a dropped duplicate is not
        also reported as cleaned."""
        for item in proposed:
            profile = self._fill_profile.apply(
                FillCharacterProfileRequest(profile, item)
            ).data.profile
        return profile

    def _build(
        self,
        request: ApproveWorldChangesRequest,
        world: WorldState,
        refs: References,
        built: "_Built",
        aliases: Mapping[StableId, tuple[str, ...]],
        profiles: Mapping[StableId, list[CandidateProfile]],
    ) -> None:
        """Turn every item into an operation; unresolvable ones are dropped.

        ``world`` already holds what the redirects add."""
        candidate = request.candidate
        entities = refs.entities
        for index, item in enumerate(candidate.new_entities):
            key = ("new_entities", index)
            if key in built.drops:
                continue
            changed = self._changed_conditions(built, key, (), item.conditions)
            is_character = item.kind is EntityKind.CHARACTER
            if is_character and item.description:
                built.cleaned.append(
                    CleanedItem(key, CleanCause.CHARACTER_DESCRIPTION, (item.description,))
                )
            profile = self._changed_profile(
                built, key, item.kind, CharacterProfile(), item.profile
            )
            if is_character:
                profile = self._filled(
                    profile, profiles.get(entities[item.local_ref], ())
                )
            built.item(key, refs, lambda: CreateEntity(
                WorldEntity(
                    id=entities[item.local_ref],
                    kind=item.kind,
                    label=item.label,
                    description="" if is_character else item.description,
                    actor=ActorProfile(ActorRole.NEUTRAL) if is_character else None,
                    conditions=changed.conditions,
                    aliases=aliases.get(entities[item.local_ref], item.aliases),
                    profile=profile,
                )
            ), item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

        updated: dict[StableId, WorldEntity] = {}
        for index, item in enumerate(candidate.entity_updates):
            key = ("entity_updates", index)

            def update(item=item, key=key) -> StateOperation | None:
                entity_id = refs.entity(item.handle)
                try:
                    stored = world.entity(entity_id)
                except DomainError as error:
                    raise UnknownReference(str(error)) from error
                # Several updates of one entity build on each other.
                current = updated.get(entity_id, stored)
                changed = self._changed_conditions(
                    built, key, current.conditions,
                    item.new_conditions, item.ended_conditions,
                )
                entity = replace(
                    current,
                    conditions=changed.conditions,
                    aliases=aliases.get(entity_id, current.aliases),
                    profile=self._changed_profile(
                        built, key, current.kind, current.profile, item.profile
                    ),
                )
                if entity == current:
                    return None
                updated[entity_id] = entity
                return UpdateEntity(entity)

            built.item(
                key, refs, update, item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN
            )

        for index, item in enumerate(candidate.removed_links):
            built.item(
                ("removed_links", index),
                refs,
                lambda item=item: RemoveLink(resolve(item.handle, request.link_handles)),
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
                lambda item=item: RemoveFact(resolve(item.handle, request.fact_handles)),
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
            if ("deactivated_entities", index) in built.drops:
                continue

            def deactivate(item=item) -> StateOperation:
                entity_id = resolve(item.handle, request.entity_handles)
                if request.sequence is None or world.entity(entity_id).kind is not EntityKind.ITEM:
                    raise ValidationError(
                        "Nur Gegenstände können in einem Zug stillgelegt werden",
                        code=InvariantCode.DEACTIVATE_NOT_ALLOWED,
                        subject_id=entity_id,
                    )
                return DeactivateEntity(entity_id, request.sequence)

            built.item(
                ("deactivated_entities", index), refs, deactivate, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

        for index, item in enumerate(candidate.scene):
            built.scene_item(("scene", index), refs, item.reference, item.evidence)

    def _changed_conditions(
        self, built: "_Built", key: ItemKey, current, new, ended=()
    ) -> ChangedConditions:
        """The conditions after one item; what it leaves out is remembered."""
        changed = self._condition_changes.apply(
            ApplyConditionChangesRequest(current, new, ended)
        ).data
        built.cleaned.append(
            CleanedItem(key, CleanCause.MOMENTARY_CONDITION, changed.momentary)
        )
        built.cleaned.append(
            CleanedItem(key, CleanCause.UNKNOWN_CONDITION, changed.unknown)
        )
        return changed

    def _changed_profile(
        self,
        built: "_Built",
        key: ItemKey,
        kind: EntityKind,
        current: CharacterProfile,
        proposed: CandidateProfile | None,
    ) -> CharacterProfile:
        """The profile after one item; what it leaves out is remembered."""
        if proposed is None:
            return current
        filled = self._fill_profile.apply(
            FillCharacterProfileRequest(current, proposed)
        ).data
        if kind is not EntityKind.CHARACTER:
            texts = (*filled.profile.filled().values(), *filled.unusable)
            built.cleaned.append(CleanedItem(key, CleanCause.UNUSABLE_PROFILE_TEXT, texts))
            return current
        built.cleaned.append(
            CleanedItem(key, CleanCause.UNUSABLE_PROFILE_TEXT, filled.unusable)
        )
        built.cleaned.append(
            CleanedItem(key, CleanCause.PROFILE_ALREADY_FILLED, filled.already_filled)
        )
        return filled.profile

    # ----------------------------------------------------------------- units

    def _units(self, built: "_Built", world: WorldState) -> tuple[Unit, ...]:
        """Group the items: a move is one unit, everything else stands alone.

        A move is a removed ``located_in`` link plus an added one for the same
        source; kept or dropped as a pair, so a failing new place leaves the
        old one in place. An item that is handed over or put down works the
        same way: its removed ``possesses`` (or ``located_in``) link and the
        added ``possesses`` or ``located_in`` link for the same item are a pair.
        """
        by_area: dict[str, list[Item]] = {}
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
        kept_places = self._last_location.apply(
            KeepLastLocationRequest(
                world,
                tuple(
                    removal.operation.link_id
                    for removal in by_area.get("removed_links", [])
                    if removal.key not in pairs
                ),
            )
        ).data
        units: list[Unit] = []
        for item in by_area.get("new_entities", []) + by_area.get("entity_updates", []):
            units.append(Unit((item,)))
        for removal in by_area.get("removed_links", []):
            target = pairs.get(removal.key)
            if target is None and removal.operation.link_id in kept_places:
                built.drops[removal.key] = Drop(DropCause.LOCATION_WITHOUT_SUCCESSOR)
            elif target is None:
                units.append(Unit((removal,)))
            elif target in additions:
                units.append(Unit((removal, additions[target])))
            else:
                # The new place could not even be built: the old one stays.
                built.drops[removal.key] = Drop(DropCause.PAIR, dependency=target)
        for item in by_area.get("added_links", []):
            if item.key not in paired:
                units.append(Unit((item,)))
        for item in by_area.get("removed_facts", []) + by_area.get("added_facts", []):
            units.append(Unit((item,)))
        for item in by_area.get("deactivated_entities", []):
            units.append(Unit((item,)))
        return tuple(units)


class _Built:
    """The items that could be built, plus what could not."""

    def __init__(self, refs: References, drops: dict[ItemKey, Drop]) -> None:
        self._refs = refs
        self.drops = drops
        self.items: list[Item] = []
        self.scene: list[SceneEntry] = []
        self.attempts: dict[ItemKey, tuple[StableId, RelationKind, StableId]] = {}
        self.cleaned: list[CleanedItem] = []

    def attempt(
        self, key: ItemKey, source: StableId, kind: RelationKind, target: StableId
    ) -> None:
        """Remember an added link by its ends, so a move or handover can be paired even if it fails."""
        self.attempts[key] = (source, kind, target)

    def item(self, key: ItemKey, refs, build, evidence, *, unknown: InvariantCode) -> None:
        refs.take_needs()
        try:
            operation = build()
        except UnusableReference as error:
            self.drops[key] = Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except UnknownReference as error:
            self.drops[key] = Drop(
                DropCause.UNKNOWN_REFERENCE, unknown, error.shape, reason=str(error)
            )
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self.drops[key] = Drop(DropCause.INVARIANT, code, reason=str(error))
        else:
            # ``None``: nothing of the item is left to apply; it is not dropped.
            if operation is not None:
                self.items.append(Item(key, operation, evidence, refs.take_needs()))

    def scene_item(self, key: ItemKey, refs, reference: str, evidence) -> None:
        refs.take_needs()
        try:
            location = refs.entity(reference)
        except UnusableReference as error:
            self.drops[key] = Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except UnknownReference as error:
            self.drops[key] = Drop(
                DropCause.UNKNOWN_REFERENCE,
                InvariantCode.ENTITY_UNKNOWN,
                error.shape,
                reason=str(error),
            )
        else:
            self.scene.append(
                SceneEntry(
                    location,
                    Item(key, SetSceneLocations((location,)), evidence, refs.take_needs()),
                )
            )


_PLACEMENT = (RelationKind.LOCATED_IN, RelationKind.POSSESSES)
"""Links that say where a thing is or who has it; changing one is a move."""


def _thing(kind: RelationKind, source: StableId, target: StableId) -> StableId:
    """The thing a placement link is about: the item for ``possesses``, else the source."""
    return target if kind is RelationKind.POSSESSES else source
