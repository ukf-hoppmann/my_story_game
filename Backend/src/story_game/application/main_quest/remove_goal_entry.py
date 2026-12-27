"""The user removes a counted entry of an open goal (``story-turn`` rule 9)."""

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
from story_game.application.main_quest.stage_changes import without_entry
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    StateChangeWriter,
)
from story_game.domain import GameState, GoalStatus, StableId


@dataclass(frozen=True, slots=True)
class RemoveGoalEntryRequest(GoalRequest):
    stage: int
    """Positions, both from 0."""
    entry: int


class RemoveGoalEntry:
    """Leaf: one counted entry goes, as a revision without a turn."""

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
        self, request: RemoveGoalEntryRequest
    ) -> OperationResult[GameState, GameStateOperationError | GoalError]:
        loaded = load_member_goal(self._run_reader, self._state_reader, request)
        if isinstance(loaded, Failure):
            return loaded
        goal = loaded.data.goal
        if goal.status is not GoalStatus.OPEN:
            return Failure(GoalError(GoalErrorKind.GOAL_NOT_OPEN))
        if not (
            0 <= request.stage < len(goal.stages)
            and 0 <= request.entry < len(goal.stages[request.stage].entries)
        ):
            return Failure(GoalError(GoalErrorKind.GOAL_ENTRY_NOT_FOUND))
        stages = without_entry(goal.stages, request.stage, request.entry)
        return commit_goal(
            self._writer, self._new_id(), request, replace(goal, stages=stages)
        )


__all__ = ["RemoveGoalEntry", "RemoveGoalEntryRequest"]
