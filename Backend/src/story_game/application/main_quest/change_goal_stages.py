"""The user changes the stages of an open goal (``story-turn`` rule 9)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from story_game.application.contracts import Failure, OperationResult
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import (
    GoalRequest,
    commit_goal,
    load_member_goal,
)
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    StateChangeWriter,
)
from story_game.domain import (
    MAX_GOAL_STAGES,
    GameState,
    Goal,
    GoalStage,
    GoalStatus,
    StableId,
    ValidationError,
    all_stages_full,
)


@dataclass(frozen=True, slots=True)
class StageEdit:
    """A stage as the user wants it."""

    text: str
    target: int
    keeps: int | None
    """Position of the former stage whose entries stay; ``None``: none."""


@dataclass(frozen=True, slots=True)
class ChangeGoalStagesRequest(GoalRequest):
    stages: tuple[StageEdit, ...]
    """All of them; they replace what the goal has."""


class ChangeGoalStages:
    """Leaf: new stages, as a revision without a turn.

    A change after which every stage were full is refused: the user cannot mark
    a goal as completed.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        state_reader: GameStateReader,
        writer: StateChangeWriter,
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self._run_reader = run_reader
        self._state_reader = state_reader
        self._writer = writer
        self._new_id = new_id

    def apply(
        self, request: ChangeGoalStagesRequest
    ) -> OperationResult[GameState, GameStateOperationError | GoalError]:
        loaded = load_member_goal(self._run_reader, self._state_reader, request)
        if isinstance(loaded, Failure):
            return loaded
        goal = loaded.data.goal
        if goal.status is not GoalStatus.OPEN:
            return Failure(GoalError(GoalErrorKind.GOAL_NOT_OPEN))
        stages = _stages(goal, request.stages)
        if stages is None:
            return Failure(GoalError(GoalErrorKind.GOAL_STAGES_INVALID))
        if all_stages_full(stages):
            return Failure(GoalError(GoalErrorKind.GOAL_STAGES_COMPLETE))
        return commit_goal(
            self._writer, self._new_id(), request, replace(goal, stages=stages)
        )


def _stages(goal: Goal, edits: tuple[StageEdit, ...]) -> tuple[GoalStage, ...] | None:
    """``None`` when the stages are not possible."""
    if not 1 <= len(edits) <= MAX_GOAL_STAGES:
        return None
    kept = [edit.keeps for edit in edits if edit.keeps is not None]
    if len(kept) != len(set(kept)):
        return None
    if any(not 0 <= position < len(goal.stages) for position in kept):
        return None
    try:
        return tuple(
            GoalStage(
                edit.text,
                edit.target,
                () if edit.keeps is None else goal.stages[edit.keeps].entries,
            )
            for edit in edits
        )
    except ValidationError:
        return None


__all__ = ["ChangeGoalStages", "ChangeGoalStagesRequest", "StageEdit"]
