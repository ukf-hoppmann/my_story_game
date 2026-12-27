"""Load the goal a user wants to act on, with the checks all actions share."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunConflict,
)
from story_game.application.game_state.membership import load_member_run
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    GameStateStoreError,
    StateChangeWriter,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    Goal,
    InvalidReferenceError,
    StableId,
    StateRevision,
    UpdateGoal,
)


@dataclass(frozen=True, slots=True)
class GoalRequest:
    run_id: StableId
    initiator: RunInitiator
    goal_id: StableId
    base_revision: StateRevision


@dataclass(frozen=True, slots=True)
class LoadedGoal:
    state: GameState
    goal: Goal


def load_member_goal(
    run_reader: GameRunReader,
    state_reader: GameStateReader,
    request: GoalRequest,
) -> OperationResult[LoadedGoal, GameStateOperationError | GoalError]:
    """Membership, current revision, known goal and quests switched on."""
    member = load_member_run(
        run_reader,
        request.run_id,
        request.initiator.issuer,
        request.initiator.subject,
    )
    if isinstance(member, Failure):
        return member
    try:
        state = state_reader.load_state(request.run_id)
    except (GameStateStoreError, DomainError) as error:
        return Failure(map_game_state_error(error))
    if state.revision != request.base_revision:
        return Failure(
            RunConflict("Der Spielstand hat sich inzwischen geändert.")
        )
    try:
        goal = state.world.goal(request.goal_id)
    except InvalidReferenceError:
        return Failure(GoalError(GoalErrorKind.GOAL_NOT_FOUND))
    if not state.configuration.quests_enabled:
        return Failure(GoalError(GoalErrorKind.QUESTS_DISABLED))
    return Success(LoadedGoal(state, goal))


def commit_goal(
    writer: StateChangeWriter,
    change_id: StableId,
    request: GoalRequest,
    goal: Goal,
) -> OperationResult[GameState, GameStateOperationError]:
    """The changed goal as a revision without a turn."""
    try:
        changes = ApprovedChangeSet(
            change_id, request.base_revision, (UpdateGoal(goal),)
        )
        return Success(
            writer.commit_changes(
                StateChangePersistenceRequest(request.run_id, changes)
            )
        )
    except (GameStateStoreError, DomainError) as error:
        return Failure(map_game_state_error(error))


__all__ = ["GoalRequest", "LoadedGoal", "commit_goal", "load_member_goal"]
