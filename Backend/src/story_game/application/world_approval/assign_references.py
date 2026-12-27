"""Settle what every name of a proposal stands for (step 1 of the approval).

Handles in texts become names, a character gets its proper name, what is
certainly no new entity is sorted out, duplicates point at the existing entity and a being that loses its place
follows the scene. The order matters: texts are cleaned before anything
compares them, the name comes before the redirect because a new entity may be
the character just named, a valid deactivation no longer counts for the redirect, the
redirect (also onto an item that comes back) comes before the model's own "no
thing" (which saves what exists), and
the scene is followed last, because a "new" scene may be the place that was
left.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Callable, Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause, DropCause, ref_shape
from story_game.application.world_approval.approval_data import (
    ApproveWorldChangesRequest,
    Drop,
    ItemKey,
)
from story_game.application.world_approval.check_item_deactivations import (
    CheckItemDeactivations,
    CheckItemDeactivationsRequest,
)
from story_game.application.world_approval.find_body_part_items import (
    FindBodyPartItems,
    FindBodyPartItemsRequest,
)
from story_game.application.world_approval.find_only_mentioned_items import (
    FindOnlyMentionedItems,
    FindOnlyMentionedItemsRequest,
)
from story_game.application.world_approval.find_returning_items import (
    FindReturningItems,
    FindReturningItemsRequest,
)
from story_game.application.world_approval.find_no_things import (
    FindNoThings,
    FindNoThingsRequest,
)
from story_game.application.world_approval.follow_scene import (
    FollowScene,
    FollowSceneRequest,
)
from story_game.application.world_approval.name_characters import (
    NamedCharacters,
    NameCharacters,
    NameCharactersRequest,
)
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectDuplicateEntities,
    RedirectDuplicateEntitiesRequest,
    RedirectedEntities,
)
from story_game.application.world_approval.references import References
from story_game.application.world_approval.replace_text_handles import (
    ReplacedTexts,
    ReplaceTextHandles,
    ReplaceTextHandlesRequest,
)
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.domain import InvariantCode, StableId, WorldEntity, WorldState


@dataclass(frozen=True, slots=True)
class AssignedReferences:
    proposal: ApproveWorldChangesRequest
    """The request with the cleaned and completed candidate."""
    references: References
    redirected: RedirectedEntities
    drops: Mapping[ItemKey, Drop]
    cleaned: tuple[CleanedItem, ...]
    labels: Mapping[StableId, str] = field(default_factory=dict)
    """The new label of every character the proposal gives its name."""

    @property
    def merged(self) -> frozenset[StableId]:
        """What the redirected new entities point at."""
        return frozenset(
            self.references.entities[
                self.proposal.candidate.new_entities[redirect.index].local_ref
            ]
            for redirect in self.redirected.redirects
        )


class AssignReferences:
    """Map every usable reference to an ID; a new entity gets one here.

    A local reference that shadows a handle or is used twice is unusable: every
    entity item with it is dropped, and so is everything naming it. Each of the
    rules is skipped with ``None``.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId],
        text_handles: ReplaceTextHandles | None,
        body_parts: FindBodyPartItems | None,
        deactivations: CheckItemDeactivations | None,
        redirect_duplicates: RedirectDuplicateEntities | None,
        no_things: FindNoThings | None,
        follow_scene: FollowScene | None,
        name_characters: NameCharacters | None,
        only_mentioned: FindOnlyMentionedItems | None,
        returning_items: FindReturningItems | None,
    ) -> None:
        self._new_id = new_id
        self._text_handles = text_handles
        self._body_parts = body_parts
        self._deactivations = deactivations
        self._redirect_duplicates = redirect_duplicates
        self._no_things = no_things
        self._follow_scene = follow_scene
        self._name_characters = name_characters
        self._only_mentioned = only_mentioned
        self._returning_items = returning_items

    def apply(
        self, request: ApproveWorldChangesRequest
    ) -> Success[AssignedReferences]:
        replaced = self._replace_handles(request)
        request = replace(request, candidate=replaced.candidate)
        named = self._name(request)
        request = replace(request, candidate=named.candidate)
        drops: dict[ItemKey, Drop] = {}
        references = self._entity_references(request, drops)
        used_up = self._used_up_items(request, references, drops)
        redirected = self._redirect(request, references, drops, used_up, named.labels)
        self._drop_no_things(request, references, drops)
        self._drop_only_mentioned(request, references, drops)
        request, followed = self._follow(request, references)
        return Success(
            AssignedReferences(
                request,
                references,
                redirected,
                drops,
                (*replaced.cleaned, *named.cleaned, *followed),
                named.labels,
            )
        )

    def _replace_handles(self, request: ApproveWorldChangesRequest) -> ReplacedTexts:
        if self._text_handles is None:
            return ReplacedTexts(request.candidate)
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

    def _name(self, request: ApproveWorldChangesRequest) -> NamedCharacters:
        if self._name_characters is None:
            return NamedCharacters(request.candidate, {})
        return self._name_characters.apply(
            NameCharactersRequest(
                request.world, request.candidate, request.entity_handles
            )
        ).data

    def _entity_references(
        self, request: ApproveWorldChangesRequest, drops: dict[ItemKey, Drop]
    ) -> References:
        candidate = request.candidate
        counts: dict[str, int] = {}
        for item in candidate.new_entities:
            counts[item.local_ref] = counts.get(item.local_ref, 0) + 1
        known = dict(request.entity_handles)
        entities = dict(known)
        poisoned: dict[str, ItemKey] = {}
        new_entities: dict[StableId, ItemKey] = {}
        body_parts: frozenset[int] = frozenset()
        if self._body_parts is not None:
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
        self,
        request: ApproveWorldChangesRequest,
        references: References,
        drops: dict[ItemKey, Drop],
    ) -> frozenset[StableId]:
        """The items whose deactivation holds; one still in use is dropped."""
        if self._deactivations is None:
            return frozenset()
        checked = self._deactivations.apply(
            CheckItemDeactivationsRequest(
                request.world,
                request.candidate,
                request.entity_handles,
                request.sequence,
                frozenset(references.poisoned),
            )
        ).data
        for index in checked.still_in_use:
            drops["deactivated_entities", index] = Drop(DropCause.STILL_IN_USE)
        return checked.used_up

    def _redirect(
        self,
        request: ApproveWorldChangesRequest,
        references: References,
        drops: dict[ItemKey, Drop],
        used_up: frozenset[StableId],
        labels: Mapping[StableId, str],
    ) -> RedirectedEntities:
        """Point duplicates at their target; each counts as a dropped item."""
        if self._redirect_duplicates is None:
            return RedirectedEntities(
                references.entities,
                aliases=_former_labels(request.world, labels),
            )
        found = self._redirect_duplicates.apply(
            RedirectDuplicateEntitiesRequest(
                request.world,
                request.candidate,
                references.entities,
                request.entity_handles,
                used_up,
                labels,
                self._returnable(request, references),
            )
        ).data
        references.entities = dict(found.entity_ids)
        for redirect in found.redirects:
            target = redirect.target_index
            drops["new_entities", redirect.index] = Drop(
                redirect.cause,
                dependency=None if target is None else ("new_entities", target),
            )
        return found

    def _returnable(
        self, request: ApproveWorldChangesRequest, references: References
    ) -> tuple[WorldEntity, ...]:
        if self._returning_items is None:
            return ()
        return self._returning_items.apply(
            FindReturningItemsRequest(
                request.world, request.candidate, references.entities
            )
        ).data

    def _drop_no_things(
        self,
        request: ApproveWorldChangesRequest,
        references: References,
        drops: dict[ItemKey, Drop],
    ) -> None:
        if self._no_things is None:
            return
        found = self._no_things.apply(
            FindNoThingsRequest(
                request.candidate,
                frozenset(index for area, index in drops if area == "new_entities"),
            )
        ).data
        for index in sorted(found):
            key = ("new_entities", index)
            local_ref = request.candidate.new_entities[index].local_ref
            drops[key] = Drop(DropCause.NOT_A_THING)
            references.poisoned.setdefault(local_ref, key)
            references.entities.pop(local_ref, None)

    def _drop_only_mentioned(
        self,
        request: ApproveWorldChangesRequest,
        references: References,
        drops: dict[ItemKey, Drop],
    ) -> None:
        if self._only_mentioned is None:
            return
        found = self._only_mentioned.apply(
            FindOnlyMentionedItemsRequest(
                request.narration,
                request.world,
                request.candidate,
                references.entities,
                frozenset(index for area, index in drops if area == "new_entities"),
            )
        ).data
        for index in sorted(found):
            key = ("new_entities", index)
            drops[key] = Drop(DropCause.ONLY_MENTIONED)
            # Duplicates pointing at it fall with it.
            gone = references.entities[
                request.candidate.new_entities[index].local_ref
            ]
            for local_ref in [
                name for name, entity_id in references.entities.items() if entity_id == gone
            ]:
                references.poisoned.setdefault(local_ref, key)
                references.entities.pop(local_ref)

    def _follow(
        self, request: ApproveWorldChangesRequest, references: References
    ) -> tuple[ApproveWorldChangesRequest, tuple[CleanedItem, ...]]:
        """The request with completed moves, and what was completed."""
        if self._follow_scene is None:
            return request, ()
        followed = self._follow_scene.apply(
            FollowSceneRequest(
                request.world,
                request.candidate,
                references.entities,
                request.link_handles,
            )
        ).data
        return replace(request, candidate=followed.candidate), tuple(
            CleanedItem(
                ("removed_links", index), CleanCause.FOLLOWED_SCENE, (followed.place,)
            )
            for index in followed.followed
        )


def _former_labels(
    world: WorldState, labels: Mapping[StableId, str]
) -> dict[StableId, tuple[str, ...]]:
    """The aliases of a renamed character when nothing redirects: the domain
    only takes a new label if the former one stays."""
    return {
        entity.id: (entity.label, *entity.aliases)
        for entity in world.entities
        if entity.id in labels
    }


__all__ = ["AssignReferences", "AssignedReferences"]
