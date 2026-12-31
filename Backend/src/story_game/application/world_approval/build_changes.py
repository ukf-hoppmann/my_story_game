"""Make one operation of every proposal item (step 2 of the approval).

Every kind of item has its own function. What cannot be resolved or cannot even
be built is dropped here; whether an operation holds is checked when it is
applied. New links and facts get their ID here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.llm import (
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateProfile,
    CandidateRemoval,
)
from story_game.application.world_approval.approval_data import (
    ApproveWorldChangesRequest,
    Drop,
    Item,
    ItemKey,
    SceneEntry,
)
from story_game.application.world_approval.build_entity_changes import (
    BuildEntityChanges,
)
from story_game.application.world_approval.built_items import BuiltItems
from story_game.application.world_approval.group_changes import LinkEnds
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectedEntities,
)
from story_game.application.world_approval.references import References, resolve
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.domain import (
    AddFact,
    AddLink,
    DeactivateEntity,
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    InactiveReason,
    InvariantCode,
    ReactivateEntity,
    RemoveFact,
    RemoveLink,
    StableId,
    StateOperation,
    StorySequence,
    ValidationError,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class BuildChangesRequest:
    proposal: ApproveWorldChangesRequest
    """With the candidate the items are built from."""
    references: References
    redirected: RedirectedEntities
    drops: Mapping[ItemKey, Drop]
    """Items left out already; new entities and deactivations skip them."""
    labels: Mapping[StableId, str] = field(default_factory=dict)
    """The new label of every character the proposal gives its name."""


@dataclass(frozen=True, slots=True)
class BuiltChanges:
    world: WorldState
    """The world before the proposal, already holding ``kept``."""
    kept: tuple[StateOperation, ...]
    """What redirects bring back and add to existing entities; approved whatever
    else falls."""
    items: tuple[Item, ...]
    scene: tuple[SceneEntry, ...]
    attempts: Mapping[ItemKey, LinkEnds]
    drops: Mapping[ItemKey, Drop]
    cleaned: tuple[CleanedItem, ...]


class BuildChanges:
    """Turn every item into an operation; unresolvable ones are dropped."""

    def __init__(
        self,
        new_id: Callable[[], StableId],
        entity_changes: BuildEntityChanges,
    ) -> None:
        self._new_id = new_id
        self._entity_changes = entity_changes

    def apply(self, request: BuildChangesRequest) -> Success[BuiltChanges]:
        proposal = request.proposal
        candidate = proposal.candidate
        redirected = request.redirected
        profiles = _redirected_profiles(request)
        world = proposal.world
        returned = _returned(request)
        for operation in returned:
            world = world.apply_operation(operation)
        updates = self._entity_changes.redirect_updates(
            world, redirected, profiles, request.labels
        )
        for operation in updates:
            world = world.apply_operation(operation)
        kept = (*returned, *updates)

        built = BuiltItems(request.references, request.drops)
        self._entity_changes.new_entities(
            built, candidate, redirected.aliases, profiles, _since(proposal)
        )
        self._entity_changes.entity_updates(
            built, world, candidate, redirected.aliases, request.labels
        )
        self._removed_links(built, proposal)
        self._added_links(built, proposal)
        self._removed_facts(built, proposal)
        self._added_facts(built, proposal)
        self._deactivations(built, world, proposal)
        self._scene(built, proposal)
        return Success(
            BuiltChanges(
                world,
                kept,
                tuple(built.items),
                tuple(built.scene),
                built.attempts,
                built.drops,
                tuple(built.cleaned),
            )
        )

    def _removed_links(
        self, built: BuiltItems, proposal: ApproveWorldChangesRequest
    ) -> None:
        for index, item in enumerate(proposal.candidate.removed_links):

            def remove(item: CandidateRemoval = item) -> StateOperation:
                return RemoveLink(resolve(item.handle, proposal.link_handles))

            built.item(
                ("removed_links", index), remove, item.evidence,
                unknown=InvariantCode.LINK_UNKNOWN,
            )

    def _added_links(
        self, built: BuiltItems, proposal: ApproveWorldChangesRequest
    ) -> None:
        for index, item in enumerate(proposal.candidate.added_links):
            key = ("added_links", index)

            def link(
                item: CandidateLink = item, key: ItemKey = key
            ) -> StateOperation:
                link_id = self._new_id()
                source = built.references.entity(item.source_ref)
                target = built.references.entity(item.target_ref)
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

            built.item(key, link, item.evidence, unknown=InvariantCode.ENTITY_UNKNOWN)

    def _removed_facts(
        self, built: BuiltItems, proposal: ApproveWorldChangesRequest
    ) -> None:
        for index, item in enumerate(proposal.candidate.removed_facts):

            def remove(item: CandidateRemoval = item) -> StateOperation:
                return RemoveFact(resolve(item.handle, proposal.fact_handles))

            built.item(
                ("removed_facts", index), remove, item.evidence,
                unknown=InvariantCode.FACT_UNKNOWN,
            )

    def _added_facts(
        self, built: BuiltItems, proposal: ApproveWorldChangesRequest
    ) -> None:
        for index, item in enumerate(proposal.candidate.added_facts):

            def fact(item: CandidateFact = item) -> StateOperation:
                if item.lifetime is CandidateLifetime.MOMENTARY:
                    raise ValidationError(
                        "Momentane Fakten werden nicht gespeichert",
                        code=InvariantCode.MOMENTARY_FACT,
                    )
                fact_id = self._new_id()
                subject = (
                    None
                    if item.subject_ref is None
                    else built.references.entity(item.subject_ref)
                )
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
                        active_since=_since(proposal),
                    )
                )

            built.item(
                ("added_facts", index), fact, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

    def _deactivations(
        self,
        built: BuiltItems,
        world: WorldState,
        proposal: ApproveWorldChangesRequest,
    ) -> None:
        for index, item in enumerate(proposal.candidate.deactivated_entities):
            if ("deactivated_entities", index) in built.drops:
                continue

            def deactivate(item: CandidateRemoval = item) -> StateOperation:
                entity_id = resolve(item.handle, proposal.entity_handles)
                if proposal.sequence is None or world.entity(entity_id).kind is not EntityKind.ITEM:
                    raise ValidationError(
                        "Nur Gegenstände können in einem Zug stillgelegt werden",
                        code=InvariantCode.DEACTIVATE_NOT_ALLOWED,
                        subject_id=entity_id,
                    )
                return DeactivateEntity(
                    entity_id, proposal.sequence, InactiveReason.USED_UP
                )

            built.item(
                ("deactivated_entities", index), deactivate, item.evidence,
                unknown=InvariantCode.ENTITY_UNKNOWN,
            )

    def _scene(self, built: BuiltItems, proposal: ApproveWorldChangesRequest) -> None:
        for index, item in enumerate(proposal.candidate.scene):
            built.scene_item(("scene", index), item.reference, item.evidence)


def _returned(request: BuildChangesRequest) -> tuple[StateOperation, ...]:
    """The reactivations of the items that come back, each once."""
    redirected = request.redirected
    new_entities = request.proposal.candidate.new_entities
    return tuple(
        ReactivateEntity(entity_id, _since(request.proposal))
        for entity_id in dict.fromkeys(
            redirected.entity_ids[new_entities[redirect.index].local_ref]
            for redirect in redirected.redirects
            if redirect.cause is DropCause.RETURNED
        )
    )


def _since(proposal: ApproveWorldChangesRequest) -> StorySequence:
    """Since which turn what the proposal brings is active; the opening is 1."""
    return proposal.sequence or StorySequence(1)


def _redirected_profiles(
    request: BuildChangesRequest,
) -> dict[StableId, list[CandidateProfile]]:
    """The profiles redirected duplicates bring along, by their target."""
    profiles: dict[StableId, list[CandidateProfile]] = {}
    redirected = request.redirected
    for redirect in redirected.redirects:
        item = request.proposal.candidate.new_entities[redirect.index]
        if item.profile is not None:
            target = redirected.entity_ids[item.local_ref]
            profiles.setdefault(target, []).append(item.profile)
    return profiles


__all__ = ["BuildChanges", "BuildChangesRequest", "BuiltChanges"]
