"""Approve the main-quest part of a turn: the end of the quest, the next one.

The last step of the world-change approval (``story-turn`` rule 4, "Goals") and
the whole approval of a repeated check. Nothing here writes state.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from story_game.application.contracts import Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    DropCause,
    NullDiagnosticsLog,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import MainQuestOutcome
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    DroppedItem,
)
from story_game.domain import (
    ActorRole,
    AddGoal,
    DomainError,
    Goal,
    GoalKind,
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    InvariantCode,
    StableId,
    StorySequence,
    UpdateGoal,
    WorldState,
)

END_AREA = "main_quest_end"
NEXT_AREA = "main_quest_next"

_ENDED_STATUS = {
    MainQuestOutcome.COMPLETED: GoalStatus.COMPLETED,
    MainQuestOutcome.FAILED: GoalStatus.FAILED,
}


def _filled(
    quest: Goal, outcome: MainQuestOutcome, sequence: StorySequence
) -> tuple[GoalStage, ...]:
    if outcome is not MainQuestOutcome.COMPLETED:
        return quest.stages
    return tuple(
        replace(stage, entries=(GoalStageEntry(stage.text, sequence),))
        for stage in quest.stages
    )


@dataclass(frozen=True, slots=True)
class ApproveGoalsRequest:
    world: WorldState
    """The world whose goals and player characters the candidate is about."""
    candidate: MainQuestCandidate
    origin: ProposalOrigin
    sequence: StorySequence
    """The turn that ends the quest and begins the next one."""


@dataclass(frozen=True, slots=True)
class ApprovedGoals:
    operations: tuple[ApprovedOperation, ...]
    dropped: tuple[DroppedItem, ...]
    proposed: int
    """How many parts the candidate had; each counts as one proposal item."""


class ApproveGoals:
    """An end needs a quote; a new quest only when none stays open.

    The new main quest belongs to every player character. Title and description
    of an existing goal are never changed, and no side goal is added.
    """

    def __init__(
        self,
        new_id: Callable[[], StableId] = StableId.new,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._new_id = new_id
        self._diagnostics = diagnostics

    def apply(self, request: ApproveGoalsRequest) -> Success[ApprovedGoals]:
        candidate = request.candidate
        world = request.world
        operations: list[ApprovedOperation] = []
        dropped: list[DroppedItem] = []
        if candidate.end is not None:
            world = self._end(request, world, candidate.end, operations, dropped)
        if candidate.next is not None:
            self._add(request, world, candidate.next, operations, dropped)
        proposed = sum(part is not None for part in (candidate.end, candidate.next))
        return Success(ApprovedGoals(tuple(operations), tuple(dropped), proposed))

    def _end(
        self,
        request: ApproveGoalsRequest,
        world: WorldState,
        end: MainQuestEnd,
        operations: list[ApprovedOperation],
        dropped: list[DroppedItem],
    ) -> WorldState:
        if end.quote is None:
            self._drop(
                request, END_AREA, end, InvariantCode.GOAL_END_WITHOUT_QUOTE, dropped
            )
            return world
        try:
            quest = world.goal(end.goal_id)
            if quest.status is not GoalStatus.OPEN:
                self._drop(
                    request, END_AREA, end, InvariantCode.GOAL_PERIOD_INVALID, dropped
                )
                return world
            operation = UpdateGoal(
                replace(
                    quest,
                    status=_ENDED_STATUS[end.outcome],
                    ended_at=request.sequence,
                    stages=_filled(quest, end.outcome, request.sequence),
                )
            )
            world = world.apply_operation(operation)
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self._drop(request, END_AREA, end, code, dropped, str(error))
            return world
        operations.append(ApprovedOperation(operation, end.quote))
        return world

    def _add(
        self,
        request: ApproveGoalsRequest,
        world: WorldState,
        proposed: ProposedMainQuest,
        operations: list[ApprovedOperation],
        dropped: list[DroppedItem],
    ) -> None:
        players = tuple(
            entity.id
            for entity in world.active_entities
            if entity.actor is not None and entity.actor.role is ActorRole.PLAYER
        )
        try:
            operation = AddGoal(
                Goal(
                    self._new_id(),
                    GoalKind.MAIN,
                    proposed.title,
                    proposed.description,
                    GoalStatus.OPEN,
                    players,
                    started_at=request.sequence,
                    stages=tuple(
                        GoalStage(stage.text, stage.target) for stage in proposed.stages
                    ),
                )
            )
            world.apply_operation(operation)
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self._drop(request, NEXT_AREA, proposed, code, dropped, str(error))
            return
        operations.append(ApprovedOperation(operation, None))

    def _drop(
        self,
        request: ApproveGoalsRequest,
        area: str,
        item: MainQuestEnd | ProposedMainQuest,
        code: InvariantCode,
        dropped: list[DroppedItem],
        reason: str | None = None,
    ) -> None:
        content = self._diagnostics.content(
            "approve_world_changes.dropped",
            area=area,
            index=0,
            item=item,
            reason=reason,
        )
        self._diagnostics.record(
            ProposalItemDropped(
                proposal=request.origin,
                area=area,
                index=0,
                code=code,
                cause=DropCause.INVARIANT,
                content_id=content.content_id,
            )
        )
        dropped.append(DroppedItem(area, 0, DropCause.INVARIANT, code))


__all__ = [
    "ApproveGoals",
    "ApproveGoalsRequest",
    "ApprovedGoals",
    "END_AREA",
    "NEXT_AREA",
]
