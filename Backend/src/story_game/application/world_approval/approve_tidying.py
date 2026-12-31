"""Approve what the tidying call names as no longer relevant.

A step of the world-change approval after every other change (``story-turn``
rule 4, "Tidying"). Nothing here writes state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    DropCause,
    NullDiagnosticsLog,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import ObsoleteEntry, TurnChangeCandidate
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    DroppedItem,
)
from story_game.application.world_tidying.models import (
    MAX_TIDIED_FACTS,
    MAX_TIDIED_ITEMS,
    TidyProposal,
)
from story_game.domain import (
    AddFact,
    AddLink,
    DeactivateEntity,
    DeactivateFact,
    GrantKnowledge,
    InactiveReason,
    InvariantCode,
    ReactivateEntity,
    RemoveLink,
    SetFactVisibility,
    StableId,
    StorySequence,
    UpdateEntity,
    WorldState,
)

AREA = "obsolete"


@dataclass(frozen=True, slots=True)
class ApproveTidyingRequest:
    previous_world: WorldState
    """The world before the turn."""
    world: WorldState
    """The world with the other changes of the turn applied."""
    proposal: TidyProposal
    candidate: TurnChangeCandidate
    """The turn's own proposal; what it refers to is in use."""
    references: Mapping[str, StableId]
    """Every usable reference of ``candidate`` and what it stands for."""
    link_handles: Mapping[str, StableId]
    fact_handles: Mapping[str, StableId]
    operations: tuple[ApprovedOperation, ...]
    """What the turn does to the world otherwise, knowledge included."""
    expired: tuple[DeactivateFact | DeactivateEntity, ...]
    restated: frozenset[StableId]
    """Active facts and links, and redirected entities, the turn names again."""
    facts: frozenset[StableId]
    """The facts an added statement became or already was."""
    sequence: StorySequence
    origin: ProposalOrigin


@dataclass(frozen=True, slots=True)
class ApprovedTidying:
    operations: tuple[DeactivateFact | DeactivateEntity, ...]
    dropped: tuple[DroppedItem, ...]
    proposed: int


class ApproveTidying:
    """Deactivate the named entries that nothing in this turn uses.

    An entry the turn changes, links, names again, someone learns or that is
    gone already stays or is left to the other rules. One pass removes at most
    ``MAX_TIDIED_FACTS`` facts and ``MAX_TIDIED_ITEMS`` items.
    """

    def __init__(self, diagnostics: DiagnosticsLog = NullDiagnosticsLog()) -> None:
        self._diagnostics = diagnostics

    def apply(self, request: ApproveTidyingRequest) -> Success[ApprovedTidying]:
        gone = _gone(request)
        used = _used(request)
        facts = {fact.id for fact in request.world.facts}
        operations: list[DeactivateFact | DeactivateEntity] = []
        dropped: list[DroppedItem] = []
        seen: set[StableId] = set()
        removed_facts = removed_items = 0
        for index, entry in enumerate(request.proposal.entries):
            target = request.proposal.handles.get(entry.handle)
            code: InvariantCode | None = None
            cause: DropCause | None = None
            if target is None:
                cause = DropCause.UNKNOWN_REFERENCE
            elif target in seen:
                cause = DropCause.DUPLICATE
            elif target in gone:
                cause, code = DropCause.INVARIANT, InvariantCode.ALREADY_INACTIVE
            elif target in used:
                cause = DropCause.STILL_IN_USE
            elif target in facts:
                if removed_facts == MAX_TIDIED_FACTS:
                    cause = DropCause.OVER_LIMIT
                else:
                    removed_facts += 1
                    operations.append(DeactivateFact(target, request.sequence))
            elif removed_items == MAX_TIDIED_ITEMS:
                cause = DropCause.OVER_LIMIT
            else:
                removed_items += 1
                operations.append(DeactivateEntity(
                        target, request.sequence, InactiveReason.TIDIED
                    )
                )
            if target is not None:
                seen.add(target)
            if cause is not None:
                self._drop(request.origin, index, entry, cause, code, dropped)
        self._diagnostics.trace(
            "approve_tidying.approved",
            facts=removed_facts,
            items=removed_items,
            dropped=len(dropped),
        )
        return Success(
            ApprovedTidying(
                tuple(operations), tuple(dropped), len(request.proposal.entries)
            )
        )

    def _drop(
        self,
        origin: ProposalOrigin,
        index: int,
        entry: ObsoleteEntry,
        cause: DropCause,
        code: InvariantCode | None,
        dropped: list[DroppedItem],
    ) -> None:
        content = self._diagnostics.content(
            "approve_world_changes.dropped",
            area=AREA,
            index=index,
            item=entry,
            reason=None,
        )
        self._diagnostics.record(
            ProposalItemDropped(
                proposal=origin,
                area=AREA,
                index=index,
                code=code,
                cause=cause,
                content_id=content.content_id,
            )
        )
        dropped.append(DroppedItem(AREA, index, cause, code))


def _gone(request: ApproveTidyingRequest) -> set[StableId]:
    """What was offered and no longer counts after the turn's other changes."""
    world = request.world
    active = {entity.id for entity in world.active_entities} | {
        fact.id for fact in world.active_facts
    }
    gone = set(request.proposal.handles.values()) - active
    for operation in request.expired:
        gone.add(
            operation.fact_id
            if isinstance(operation, DeactivateFact)
            else operation.entity_id
        )
    return gone


def _used(request: ApproveTidyingRequest) -> set[StableId]:
    """Every fact and entity the turn changes, links, names or lets someone learn."""
    used = set(request.restated) | set(request.facts)
    links = {link.id: link for link in request.previous_world.links}
    links |= {link.id: link for link in request.world.links}
    linked: set[StableId] = {
        link_id for link_id in request.restated if link_id in links
    }
    for approved in request.operations:
        operation = approved.operation
        if isinstance(operation, AddLink):
            used |= {operation.link.source_id, operation.link.target_id}
        elif isinstance(operation, RemoveLink):
            linked.add(operation.link_id)
        elif isinstance(operation, UpdateEntity):
            used.add(operation.entity.id)
        elif isinstance(operation, ReactivateEntity):
            used.add(operation.entity_id)
        elif isinstance(operation, AddFact) and operation.fact.subject_id is not None:
            used.add(operation.fact.subject_id)
        elif isinstance(operation, SetFactVisibility):
            used.add(operation.fact_id)
        elif isinstance(operation, GrantKnowledge):
            used.add(operation.entry.fact_id)
    candidate = request.candidate
    linked |= {
        request.link_handles[item.handle]
        for item in candidate.removed_links
        if item.handle in request.link_handles
    }
    for link_id in linked:
        if link_id in links:
            used |= {links[link_id].source_id, links[link_id].target_id}
    used |= {
        request.fact_handles[item.fact_handle]
        for item in candidate.knowledge
        if item.fact_handle is not None and item.fact_handle in request.fact_handles
    }
    names = [
        *(item.handle for item in candidate.entity_updates),
        *(item.handle for item in candidate.deactivated_entities),
        *(ref for item in candidate.added_links for ref in (item.source_ref, item.target_ref)),
        *(item.subject_ref for item in candidate.added_facts),
    ]
    used |= {
        request.references[name]
        for name in names
        if name is not None and name in request.references
    }
    return used


__all__ = ["AREA", "ApproveTidying", "ApproveTidyingRequest", "ApprovedTidying"]
