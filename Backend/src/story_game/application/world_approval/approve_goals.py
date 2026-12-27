"""Approve the main-quest part of a turn: the end of the quest.

The last step of the world-change approval (``story-turn`` rule 4, "Goals") and
the whole approval of a repeated check. Nothing here writes state.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    DropCause,
    NullDiagnosticsLog,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import MainQuestOutcome
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    DroppedItem,
)
from story_game.domain import (
    DomainError,
    GoalStatus,
    InvariantCode,
    StorySequence,
    UpdateGoal,
    WorldState,
)

END_AREA = "main_quest_end"

_ENDED_STATUS = {
    MainQuestOutcome.COMPLETED: GoalStatus.COMPLETED,
    MainQuestOutcome.FAILED: GoalStatus.FAILED,
}


@dataclass(frozen=True, slots=True)
class ApproveGoalsRequest:
    world: WorldState
    """The world whose goals the candidate is about."""
    candidate: MainQuestCandidate
    origin: ProposalOrigin
    sequence: StorySequence
    """The turn that ends the quest."""


@dataclass(frozen=True, slots=True)
class ApprovedGoals:
    operations: tuple[ApprovedOperation, ...]
    dropped: tuple[DroppedItem, ...]
    proposed: int
    """How many parts the candidate had; each counts as one proposal item."""


class ApproveGoals:
    """An end needs a quote.

    Title and description of an existing goal are never changed, and no goal is
    added: only the user starts a main quest.
    """

    def __init__(
        self, diagnostics: DiagnosticsLog = NullDiagnosticsLog()
    ) -> None:
        self._diagnostics = diagnostics

    def apply(self, request: ApproveGoalsRequest) -> Success[ApprovedGoals]:
        end = request.candidate.end
        if end is None:
            return Success(ApprovedGoals((), (), 0))
        if end.quote is None:
            return self._drop(request, end, InvariantCode.GOAL_END_WITHOUT_QUOTE)
        try:
            quest = request.world.goal(end.goal_id)
            if quest.status is not GoalStatus.OPEN:
                return self._drop(request, end, InvariantCode.GOAL_PERIOD_INVALID)
            operation = UpdateGoal(
                replace(
                    quest,
                    status=_ENDED_STATUS[end.outcome],
                    ended_at=request.sequence,
                )
            )
            request.world.apply_operation(operation)
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            return self._drop(request, end, code, str(error))
        return Success(
            ApprovedGoals((ApprovedOperation(operation, end.quote),), (), 1)
        )

    def _drop(
        self,
        request: ApproveGoalsRequest,
        item: MainQuestEnd,
        code: InvariantCode,
        reason: str | None = None,
    ) -> Success[ApprovedGoals]:
        content = self._diagnostics.content(
            "approve_world_changes.dropped",
            area=END_AREA,
            index=0,
            item=item,
            reason=reason,
        )
        self._diagnostics.record(
            ProposalItemDropped(
                proposal=request.origin,
                area=END_AREA,
                index=0,
                code=code,
                cause=DropCause.INVARIANT,
                content_id=content.content_id,
            )
        )
        dropped = DroppedItem(END_AREA, 0, DropCause.INVARIANT, code)
        return Success(ApprovedGoals((), (dropped,), 1))


__all__ = [
    "ApproveGoals",
    "ApproveGoalsRequest",
    "ApprovedGoals",
    "END_AREA",
]
