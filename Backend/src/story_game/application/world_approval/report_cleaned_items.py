"""Report what was changed in a proposal item without dropping it."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    CleanCause,
    DiagnosticsLog,
    ProposalItemCleaned,
    ProposalOrigin,
)


@dataclass(frozen=True, slots=True)
class CleanedItem:
    key: tuple[str, int]
    """Area and position of the proposal item."""
    cause: CleanCause
    removed: tuple[str, ...]
    """What was taken out, or the place a being followed the scene to; model
    text, for the content log only."""


@dataclass(frozen=True, slots=True)
class ReportCleanedItemsRequest:
    proposal: ProposalOrigin
    items: tuple[CleanedItem, ...]


class ReportCleanedItems:
    """One text-free event per item and cause, the text in the content log."""

    def __init__(self, diagnostics: DiagnosticsLog) -> None:
        self._diagnostics = diagnostics

    def apply(self, request: ReportCleanedItemsRequest) -> Success[None]:
        for item in request.items:
            if not item.removed:
                continue
            area, index = item.key
            content = self._diagnostics.content(
                "approve_world_changes.cleaned",
                area=area,
                index=index,
                cause=item.cause.value,
                removed=list(item.removed),
            )
            self._diagnostics.record(
                ProposalItemCleaned(
                    proposal=request.proposal,
                    area=area,
                    index=index,
                    cause=item.cause,
                    count=len(item.removed),
                    content_id=content.content_id,
                )
            )
        return Success(None)


__all__ = ["CleanedItem", "ReportCleanedItems", "ReportCleanedItemsRequest"]
