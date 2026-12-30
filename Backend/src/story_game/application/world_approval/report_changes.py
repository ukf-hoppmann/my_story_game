"""Report what an approval dropped or cleaned (step 5 of the approval)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ProposalApproved,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
)
from story_game.application.llm import TurnChangeCandidate
from story_game.application.world_approval.approval_data import (
    AREAS,
    Drop,
    DroppedItem,
    ItemKey,
)
from story_game.application.world_approval.report_cleaned_items import (
    CleanedItem,
    ReportCleanedItems,
    ReportCleanedItemsRequest,
)
from story_game.domain import EntityKind, StableId, WorldState


@dataclass(frozen=True, slots=True)
class ReportChangesRequest:
    origin: ProposalOrigin
    world: WorldState
    """The world before the proposal."""
    candidate: TurnChangeCandidate
    """The candidate whose items the keys of ``drops`` and ``cleaned`` name."""
    entity_ids: Mapping[str, StableId]
    drops: Mapping[ItemKey, Drop]
    cleaned: tuple[CleanedItem, ...] = ()
    """A dropped item is not also reported as cleaned."""
    goal_items: int = 0
    """Items of the main quest; only counted here, ``ApproveGoals`` reports them."""
    goal_drops: int = 0
    tidy_items: int = 0
    """Tidying proposals; only counted here, ``ApproveTidying`` reports them."""
    tidy_drops: int = 0


class ReportChanges:
    """One text-free event per dropped or cleaned item, the counts at the end.

    The text of a dropped item goes to the content log only. The result names
    the dropped items in the order of the proposal areas.
    """

    def __init__(
        self, diagnostics: DiagnosticsLog, report_cleaned: ReportCleanedItems
    ) -> None:
        self._diagnostics = diagnostics
        self._report_cleaned = report_cleaned

    def apply(
        self, request: ReportChangesRequest
    ) -> Success[tuple[DroppedItem, ...]]:
        drops = request.drops
        self._report_drops(request)
        self._report_cleaned.apply(
            ReportCleanedItemsRequest(
                request.origin,
                tuple(item for item in request.cleaned if item.key not in drops),
            )
        )
        total = _total(request.candidate) + request.goal_items + request.tidy_items
        dropped = len(drops) + request.goal_drops + request.tidy_drops
        if dropped:
            self._diagnostics.record(
                ProposalPartiallyApproved(
                    proposal=request.origin,
                    approved=total - dropped,
                    dropped=dropped,
                )
            )
        self._diagnostics.record(
            ProposalApproved(
                proposal=request.origin,
                approved=total - dropped,
                dropped=dropped,
            )
        )
        return Success(
            tuple(
                DroppedItem(key[0], key[1], drops[key].cause, drops[key].code)
                for key in _in_order(drops)
            )
        )

    def _report_drops(self, request: ReportChangesRequest) -> None:
        drops = request.drops
        if not drops:
            return
        candidate = request.candidate
        entity_ids = request.entity_ids
        kinds: dict[StableId, EntityKind] = {
            entity.id: entity.kind for entity in request.world.entities
        }
        new_ids: set[StableId] = set()
        for new in candidate.new_entities:
            known = entity_ids.get(new.local_ref)
            if known is not None and known not in kinds:
                kinds[known] = new.kind
                new_ids.add(known)
        for key in _in_order(drops):
            area, index = key
            drop = drops[key]
            item = getattr(candidate, area)[index]
            details: dict[str, Any] = {}
            if area == "new_entities":
                details["entity_kind"] = item.kind
            if area == "added_links":
                source = entity_ids.get(item.source_ref)
                target = entity_ids.get(item.target_ref)
                details = dict(
                    link_kind=item.kind,
                    source_kind=None if source is None else kinds.get(source),
                    target_kind=None if target is None else kinds.get(target),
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
                    proposal=request.origin,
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


def _total(candidate: TurnChangeCandidate) -> int:
    return sum(len(getattr(candidate, area)) for area in AREAS)


def _in_order(drops: Mapping[ItemKey, Drop]) -> list[ItemKey]:
    return sorted(drops, key=lambda key: (AREAS.index(key[0]), key[1]))


__all__ = ["ReportChanges", "ReportChangesRequest"]
