"""The checks the user's actions on goals and main quests share."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.game_state.membership import load_member_run
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.player_input import PlayerInputStatus
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    GameStateStoreError,
    PlayerInputStore,
    StateChangeWriter,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    Goal,
    GoalKind,
    GoalStatus,
    InvalidReferenceError,
    StableId,
    StateRevision,
    UpdateGoal,
    WorldState,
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


def load_member_quests(
    run_reader: GameRunReader,
    state_reader: GameStateReader,
    run_id: StableId,
    initiator: RunInitiator,
    base_revision: StateRevision,
) -> OperationResult[GameState, GameStateOperationError | GoalError]:
    """Membership, current revision and quests switched on."""
    member = load_member_run(
        run_reader, run_id, initiator.issuer, initiator.subject
    )
    if isinstance(member, Failure):
        return member
    try:
        state = state_reader.load_state(run_id)
    except (GameStateStoreError, DomainError) as error:
        return Failure(map_game_state_error(error))
    if state.revision != base_revision:
        return Failure(
            RunConflict("Der Spielstand hat sich inzwischen geändert.")
        )
    if not state.configuration.quests_enabled:
        return Failure(GoalError(GoalErrorKind.QUESTS_DISABLED))
    return Success(state)


def load_member_goal(
    run_reader: GameRunReader,
    state_reader: GameStateReader,
    request: GoalRequest,
) -> OperationResult[LoadedGoal, GameStateOperationError | GoalError]:
    """The checks of ``load_member_quests`` and a known goal."""
    state = load_member_quests(
        run_reader,
        state_reader,
        request.run_id,
        request.initiator,
        request.base_revision,
    )
    if isinstance(state, Failure):
        return state
    try:
        goal = state.data.world.goal(request.goal_id)
    except InvalidReferenceError:
        return Failure(GoalError(GoalErrorKind.GOAL_NOT_FOUND))
    return Success(LoadedGoal(state.data, goal))


def open_main_quest(world: WorldState) -> Goal | None:
    return next(
        (
            goal
            for goal in world.goals
            if goal.kind is GoalKind.MAIN and goal.status is GoalStatus.OPEN
        ),
        None,
    )


def check_no_turn_running(
    inputs: PlayerInputStore, run_id: StableId
) -> OperationResult[None, GameStateOperationError]:
    """For an action that asks the model: refuse before the call."""
    try:
        open_input = inputs.open_input(run_id)
    except GameStateStoreError as error:
        return Failure(map_game_state_error(error))
    if open_input is not None and open_input.status is PlayerInputStatus.PENDING:
        return Failure(RunTurnInProgress("Gerade läuft ein Zug."))
    return Success(None)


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


__all__ = [
    "GoalRequest",
    "LoadedGoal",
    "check_no_turn_running",
    "commit_goal",
    "load_member_goal",
    "load_member_quests",
    "open_main_quest",
]
