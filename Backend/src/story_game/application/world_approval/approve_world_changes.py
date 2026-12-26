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
from typing import Callable

from story_game.application.world_approval.approval_data import (
    ApprovedWorldChanges,
    ApproveWorldChangesRequest,
    Drop,
    ItemKey,
)
from story_game.application.world_approval.references import (
    References,
)
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
)
from story_game.application.world_approval.build_changes import (
    BuildChanges,
    BuildChangesRequest,
)
from story_game.application.world_approval.build_entity_changes import (
    BuildEntityChanges,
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
from story_game.application.world_approval.group_changes import (
    GroupChanges,
    GroupChangesRequest,
)
from story_game.application.world_approval.keep_last_location import KeepLastLocation
from story_game.application.llm import (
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
    InvariantCode,
    StableId,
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
        self._build_changes = BuildChanges(
            new_id, BuildEntityChanges(condition_changes, fill_profile)
        )
        self._diagnostics = diagnostics
        self._redirect_duplicates = redirect_duplicates
        self._text_handles = text_handles
        self._body_parts = body_parts
        self._deactivations = deactivations
        self._follow_scene = follow_scene
        self._group_changes = GroupChanges(last_location)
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
        built = self._build_changes.apply(
            BuildChangesRequest(request, references, redirected, drops)
        ).data
        cleaned = (
            *replaced.cleaned,
            *(
                CleanedItem(("removed_links", index), CleanCause.FOLLOWED_SCENE, (followed.place,))
                for index in followed.followed
            ),
            *built.cleaned,
        )
        grouped = self._group_changes.apply(
            GroupChangesRequest(built.world, built.items, built.attempts, built.drops)
        ).data

        merged = frozenset(
            entity_ids[candidate.new_entities[redirect.index].local_ref]
            for redirect in redirected.redirects
        )
        applied = self._apply_changes.apply(
            ApplyChangesRequest(
                request.world,
                built.world,
                built.kept,
                grouped.units,
                built.scene,
                grouped.drops,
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
                cleaned,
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
