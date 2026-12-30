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

from story_game.application.contracts import Success
from story_game.application.world_approval.apply_changes import (
    ApplyChanges,
    ApplyChangesRequest,
)
from story_game.application.world_approval.approve_knowledge import (
    ApproveKnowledge,
    ApproveKnowledgeRequest,
)
from story_game.application.world_approval.approve_tidying import (
    ApprovedTidying,
    ApproveTidying,
    ApproveTidyingRequest,
)
from story_game.application.world_approval.approve_goals import (
    ApprovedGoals,
    ApproveGoals,
    ApproveGoalsRequest,
)
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    ApprovedWorldChanges,
    ApproveWorldChangesRequest,
    DroppedItem,
)
from story_game.application.world_approval.assign_references import (
    AssignedReferences,
    AssignReferences,
)
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.application.world_approval.translate_item_places import (
    TranslateItemPlaces,
    TranslateItemPlacesRequest,
)
from story_game.application.world_approval.build_changes import (
    BuildChanges,
    BuildChangesRequest,
    BuiltChanges,
)
from story_game.application.world_approval.keep_one_whereabouts import (
    KeepOneWhereabouts,
    KeepOneWhereaboutsRequest,
    OneWhereabouts,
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

    The order of the steps is the approval: assign the references
    (``AssignReferences``), build an operation per item (``BuildChanges``),
    say where what lies on an item is (``TranslateItemPlaces``), keep one
    whereabouts per item (``KeepOneWhereabouts``), group what only holds together (``GroupChanges``), apply to a working copy
    (``ApplyChanges``), then who knows which fact (``ApproveKnowledge``), then
    what no longer matters (``ApproveTidying``, only with a proposal and a turn
    number), then the main quest (``ApproveGoals``, only with a candidate and a
    turn number) and report what fell (``ReportChanges``). There is no
    threshold, so even an almost entirely invalid candidate yields a result.
    Which rules the steps follow is decided by their wiring, see
    ``build_approve_world_changes``.
    """

    def __init__(
        self,
        assign_references: AssignReferences,
        build_changes: BuildChanges,
        translate_item_places: TranslateItemPlaces | None,
        keep_one_whereabouts: KeepOneWhereabouts | None,
        group_changes: GroupChanges,
        apply_changes: ApplyChanges,
        report_changes: ReportChanges,
        approve_knowledge: ApproveKnowledge,
        approve_goals: ApproveGoals,
        approve_tidying: ApproveTidying,
    ) -> None:
        self._assign_references = assign_references
        self._build_changes = build_changes
        self._translate_item_places = translate_item_places
        self._keep_one_whereabouts = keep_one_whereabouts
        self._group_changes = group_changes
        self._apply_changes = apply_changes
        self._report_changes = report_changes
        self._approve_knowledge = approve_knowledge
        self._approve_goals = approve_goals
        self._approve_tidying = approve_tidying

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
        built, placed = self._translate(proposal, assigned, built)
        settled = self._settle(built)
        grouped = self._group_changes.apply(
            GroupChangesRequest(
                built.world,
                tuple(item for item in built.items if item.key not in settled.drops),
                {
                    key: ends
                    for key, ends in built.attempts.items()
                    if key not in settled.drops
                },
                {**built.drops, **settled.drops},
                settled.replaced,
            )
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
        knowledge = self._approve_knowledge.apply(
            ApproveKnowledgeRequest(
                applied.world,
                proposal.candidate,
                assigned.references,
                proposal.fact_handles,
                applied.facts,
                applied.drops,
                request.sequence,
            )
        ).data
        tidied = ApprovedTidying((), (), 0)
        if request.tidying is not None and request.sequence is not None:
            tidied = self._approve_tidying.apply(
                ApproveTidyingRequest(
                    previous_world=request.world,
                    world=applied.world,
                    proposal=request.tidying,
                    candidate=proposal.candidate,
                    references=assigned.references.entities,
                    link_handles=proposal.link_handles,
                    fact_handles=proposal.fact_handles,
                    operations=(
                        *applied.operations,
                        *knowledge.operations,
                    ),
                    expired=applied.expired,
                    restated=applied.restated | assigned.merged,
                    facts=frozenset(applied.facts.values()),
                    sequence=request.sequence,
                    origin=proposal.origin,
                )
            ).data
        goals = ApprovedGoals((), (), 0)
        if request.main_quest is not None and request.sequence is not None:
            # World changes never touch goals or who is a player character,
            # so the world before the proposal is the right one here.
            goals = self._approve_goals.apply(
                ApproveGoalsRequest(
                    request.world,
                    request.main_quest,
                    proposal.origin,
                    request.sequence,
                )
            ).data
        dropped = self._report_changes.apply(
            ReportChangesRequest(
                proposal.origin,
                request.world,
                proposal.candidate,
                assigned.references.entities,
                {**applied.drops, **knowledge.drops},
                (*assigned.cleaned, *built.cleaned, *placed, *applied.cleaned),
                goals.proposed,
                len(goals.dropped),
                tidied.proposed,
                len(tidied.dropped),
            )
        ).data
        return Success(
            ApprovedWorldChanges(
                (
                    *applied.operations,
                    *knowledge.operations,
                    *goals.operations,
                ),
                (*dropped, *tidied.dropped, *goals.dropped),
                applied.expired,
                tidied.operations,
            )
        )

    def _translate(
        self,
        proposal: ApproveWorldChangesRequest,
        assigned: AssignedReferences,
        built: BuiltChanges,
    ) -> tuple[BuiltChanges, tuple[CleanedItem, ...]]:
        """What lies on an item, with the whereabouts of that item instead."""
        if self._translate_item_places is None:
            return built, ()
        found = self._translate_item_places.apply(
            TranslateItemPlacesRequest(
                built.world,
                proposal.candidate,
                assigned.references.entities,
                built.items,
                tuple(entry.location_id for entry in built.scene),
                built.drops,
            )
        ).data
        return (
            replace(
                built,
                items=found.items,
                drops=found.drops,
                attempts={**built.attempts, **found.attempts},
            ),
            found.cleaned,
        )

    def _settle(self, built: BuiltChanges) -> OneWhereabouts:
        if self._keep_one_whereabouts is None:
            return OneWhereabouts({}, {})
        return self._keep_one_whereabouts.apply(
            KeepOneWhereaboutsRequest(built.world, built.items)
        ).data


__all__ = [
    "ApprovedOperation",
    "ApprovedWorldChanges",
    "ApproveWorldChanges",
    "ApproveWorldChangesRequest",
    "DroppedItem",
]
