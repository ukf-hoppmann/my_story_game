"""Approve the main-quest part of a turn: what is counted, the end, the next one.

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
from story_game.application.main_quest.count_achieved import (
    Counted,
    judge_check,
)
from story_game.application.main_quest.models import (
    Achieved,
    MainQuestCandidate,
    MainQuestCheck,
)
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
    GoalStatus,
    InvariantCode,
    StableId,
    StorySequence,
    UpdateGoal,
    WorldState,
)

END_AREA = "main_quest_end"
PROGRESS_AREA = "main_quest_progress"
NEXT_AREA = "main_quest_next"

@dataclass(frozen=True, slots=True)
class ApproveGoalsRequest:
    world: WorldState
    """The world whose goals and player characters the candidate is about."""
    candidate: MainQuestCandidate
    origin: ProposalOrigin
    sequence: StorySequence
    """The turn that ends the quest and begins the next one."""
    one_per_stage: bool = True
    """Holds in a turn; a repeated check may count several per stage."""


@dataclass(frozen=True, slots=True)
class ApprovedGoals:
    operations: tuple[ApprovedOperation, ...]
    dropped: tuple[DroppedItem, ...]
    proposed: int
    """How many parts the candidate had; each counts as one proposal item."""
    counted: tuple[Counted, ...] = ()
    """What was newly counted."""


class ApproveGoals:
    """Count what is achieved; a new quest only when none stays open.

    The new main quest belongs to every player character. Title, description and
    the texts and targets of the stages of an existing goal are never changed,
    and no side goal is added.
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
        counted: tuple[Counted, ...] = ()
        proposed = 0
        if candidate.check is not None:
            check = candidate.check
            proposed = len(check.achieved) + check.failed
            world, counted = self._check(request, world, check, operations, dropped)
        if candidate.next is not None:
            proposed += 1
            self._add(request, world, candidate.next, operations, dropped)
        return Success(
            ApprovedGoals(tuple(operations), tuple(dropped), proposed, counted)
        )

    def _check(
        self,
        request: ApproveGoalsRequest,
        world: WorldState,
        check: MainQuestCheck,
        operations: list[ApprovedOperation],
        dropped: list[DroppedItem],
    ) -> tuple[WorldState, tuple[Counted, ...]]:
        try:
            quest = world.goal(check.goal_id)
            if quest.status is not GoalStatus.OPEN:
                self._drop(
                    request,
                    END_AREA,
                    check,
                    InvariantCode.GOAL_PERIOD_INVALID,
                    dropped,
                )
                return world, ()
            judged = judge_check(
                quest.stages, check, request.sequence, request.one_per_stage
            )
            for index, code in judged.rejected:
                self._drop(
                    request,
                    PROGRESS_AREA,
                    check.achieved[index],
                    code,
                    dropped,
                    index=index,
                )
            if judged.end_code is not None:
                self._drop(request, END_AREA, check, judged.end_code, dropped)
            if not judged.counted and judged.status is None:
                return world, ()
            status = judged.status or GoalStatus.OPEN
            operation = UpdateGoal(
                replace(
                    quest,
                    status=status,
                    ended_at=None if judged.status is None else request.sequence,
                    stages=judged.stages,
                )
            )
            world = world.apply_operation(operation)
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self._drop(request, END_AREA, check, code, dropped, str(error))
            return world, ()
        if judged.status is GoalStatus.FAILED:
            evidence = check.quote
        else:
            evidence = judged.counted[-1].quote if judged.counted else None
        operations.append(ApprovedOperation(operation, evidence))
        return world, judged.counted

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
        item: MainQuestCheck | Achieved | ProposedMainQuest,
        code: InvariantCode,
        dropped: list[DroppedItem],
        reason: str | None = None,
        *,
        index: int = 0,
    ) -> None:
        content = self._diagnostics.content(
            "approve_world_changes.dropped",
            area=area,
            index=index,
            item=item,
            reason=reason,
        )
        self._diagnostics.record(
            ProposalItemDropped(
                proposal=request.origin,
                area=area,
                index=index,
                code=code,
                cause=DropCause.INVARIANT,
                content_id=content.content_id,
            )
        )
        dropped.append(DroppedItem(area, index, DropCause.INVARIANT, code))


__all__ = [
    "ApproveGoals",
    "ApproveGoalsRequest",
    "ApprovedGoals",
    "END_AREA",
    "NEXT_AREA",
    "PROGRESS_AREA",
]
