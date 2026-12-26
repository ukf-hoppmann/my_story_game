"""Approve one untrusted candidate of world changes item by item.

This is the shared funnel behind every turn extraction variant and the initial
extraction at game start: it resolves handles and local references, builds the
state operations, drops what cannot be resolved or violates a Domain invariant
(with everything that depends on it) and hands back the rest. A change of scene
also deactivates the scene facts the expiry policy names. Nothing here writes
state.
"""

from __future__ import annotations

from story_game.application.contracts import Success
from story_game.application.world_approval.apply_changes import (
    ApplyChanges,
    ApplyChangesRequest,
)
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    ApprovedWorldChanges,
    ApproveWorldChangesRequest,
    DroppedItem,
)
from story_game.application.world_approval.assign_references import AssignReferences
from story_game.application.world_approval.build_changes import (
    BuildChanges,
    BuildChangesRequest,
)
from story_game.application.world_approval.group_changes import (
    GroupChanges,
    GroupChangesRequest,
)
from story_game.application.world_approval.report_changes import (
    ReportChanges,
    ReportChangesRequest,
)


class ApproveWorldChanges:
    """Resolve and approve a candidate of world changes item by item.

    The order of the five steps is the approval: assign the references
    (``AssignReferences``), build an operation per item (``BuildChanges``),
    group what only holds together (``GroupChanges``), apply to a working copy
    (``ApplyChanges``) and report what fell (``ReportChanges``). There is no
    threshold, so even an almost entirely invalid candidate yields a result.
    Which rules the steps follow is decided by their wiring, see
    ``build_approve_world_changes``.
    """

    def __init__(
        self,
        assign_references: AssignReferences,
        build_changes: BuildChanges,
        group_changes: GroupChanges,
        apply_changes: ApplyChanges,
        report_changes: ReportChanges,
    ) -> None:
        self._assign_references = assign_references
        self._build_changes = build_changes
        self._group_changes = group_changes
        self._apply_changes = apply_changes
        self._report_changes = report_changes

    def apply(
        self, request: ApproveWorldChangesRequest
    ) -> Success[ApprovedWorldChanges]:
        assigned = self._assign_references.apply(request).data
        proposal = assigned.proposal
        built = self._build_changes.apply(
            BuildChangesRequest(
                proposal,
                assigned.references,
                assigned.redirected,
                assigned.drops,
                assigned.labels,
            )
        ).data
        grouped = self._group_changes.apply(
            GroupChangesRequest(built.world, built.items, built.attempts, built.drops)
        ).data
        applied = self._apply_changes.apply(
            ApplyChangesRequest(
                request.world,
                built.world,
                built.kept,
                grouped.units,
                built.scene,
                grouped.drops,
                assigned.merged,
                request.sequence,
            )
        ).data
        dropped = self._report_changes.apply(
            ReportChangesRequest(
                proposal.origin,
                request.world,
                proposal.candidate,
                assigned.references.entities,
                applied.drops,
                (*assigned.cleaned, *built.cleaned),
            )
        ).data
        return Success(
            ApprovedWorldChanges(applied.operations, dropped, applied.expired)
        )


__all__ = [
    "ApprovedOperation",
    "ApprovedWorldChanges",
    "ApproveWorldChanges",
    "ApproveWorldChangesRequest",
    "DroppedItem",
]
