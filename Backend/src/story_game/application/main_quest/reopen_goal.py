"""The user reopens an ended goal (``story-turn`` rule 9)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import (
    GoalRequest,
    load_member_goal,
)
from story_game.application.main_quest.stage_changes import without_last_counted
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    GameStateStoreError,
    StateChangeWriter,
)
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    GoalKind,
    GoalStatus,
    StableId,
    UpdateGoal,
)


class ReopenGoal:
    """Leaf: ended becomes open again, unless another main quest is open."""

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
        self, request: GoalRequest
    ) -> OperationResult[GameState, GameStateOperationError | GoalError]:
        loaded = load_member_goal(self._run_reader, self._state_reader, request)
        if isinstance(loaded, Failure):
            return loaded
        state, goal = loaded.data.state, loaded.data.goal
        if goal.status is GoalStatus.OPEN:
            return Failure(GoalError(GoalErrorKind.GOAL_NOT_ENDED))
        if goal.kind is GoalKind.MAIN and any(
            other.kind is GoalKind.MAIN and other.status is GoalStatus.OPEN
            for other in state.world.goals
        ):
            return Failure(GoalError(GoalErrorKind.MAIN_QUEST_ALREADY_OPEN))
        stages = goal.stages
        if goal.status is GoalStatus.COMPLETED:
            # A completed quest has every stage full; an open one must not.
            stages = without_last_counted(stages)
        try:
            changes = ApprovedChangeSet(
                self._new_id(),
                request.base_revision,
                (
                    UpdateGoal(
                        replace(
                            goal,
                            status=GoalStatus.OPEN,
                            ended_at=None,
                            stages=stages,
                        )
                    ),
                ),
            )
            return Success(
                self._writer.commit_changes(
                    StateChangePersistenceRequest(request.run_id, changes)
                )
            )
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))


__all__ = ["ReopenGoal"]
