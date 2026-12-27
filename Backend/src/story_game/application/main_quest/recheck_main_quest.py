"""„Noch mal prüfen“: the open quest against the turns since it began."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import ProposalOrigin
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.llm import MainQuestOutcome, MainQuestVerdict
from story_game.application.main_quest.check_main_quest import (
    CheckMainQuest,
    CheckMainQuestRequest,
)
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import (
    GoalRequest,
    LoadedGoal,
    load_member_goal,
)
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.application.player_input import PlayerInputStatus
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    GameStateStoreError,
    PlayerInputStore,
    StateChangeWriter,
)
from story_game.application.story_turn_errors import StoryTurnError
from story_game.application.world_approval.approve_goals import (
    ApproveGoals,
    ApproveGoalsRequest,
)
from story_game.application.world_tracking import WorldTrackingPolicy
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    GameState,
    GoalStatus,
    StableId,
    StorySequence,
)

_MAX_TURNS = 20


@dataclass(frozen=True, slots=True)
class RecheckedMainQuest:
    outcome: MainQuestOutcome
    quote: str | None
    """The sentence that ends the quest; ``None`` while it stays open."""
    state: GameState
    """A new revision only when the quest ended."""


class RecheckMainQuest:
    """Ask the model once more; an end passes the approval of the goals.

    Every reason to refuse is checked before the model call. No database
    transaction is open while the model answers; a state that changed in the
    meantime is a conflict, and nothing is stored. The next quest is not derived
    here, the next turn does that.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        state_reader: GameStateReader,
        writer: StateChangeWriter,
        inputs: PlayerInputStore,
        world_tracking: WorldTrackingPolicy,
        check: CheckMainQuest,
        approve: ApproveGoals,
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self._run_reader = run_reader
        self._state_reader = state_reader
        self._writer = writer
        self._inputs = inputs
        self._world_tracking = world_tracking
        self._check = check
        self._approve = approve
        self._new_id = new_id

    def apply(
        self, request: GoalRequest
    ) -> OperationResult[
        RecheckedMainQuest, GameStateOperationError | GoalError | StoryTurnError
    ]:
        loaded = load_member_goal(self._run_reader, self._state_reader, request)
        if isinstance(loaded, Failure):
            return loaded
        prepared = self._prepare(request, loaded.data)
        if isinstance(prepared, Failure):
            return prepared
        checked = self._check.apply(prepared.data)
        if isinstance(checked, Failure):
            checked = self._check.apply(prepared.data)
        if isinstance(checked, Failure):
            return checked
        return self._store(request, loaded.data, checked.data)

    def _prepare(
        self, request: GoalRequest, loaded: LoadedGoal
    ) -> OperationResult[
        CheckMainQuestRequest, GameStateOperationError | GoalError
    ]:
        state, goal = loaded.state, loaded.goal
        if goal.status is not GoalStatus.OPEN:
            return Failure(GoalError(GoalErrorKind.GOAL_NOT_OPEN))
        if not self._world_tracking.extraction_enabled():
            return Failure(GoalError(GoalErrorKind.WORLD_TRACKING_DISABLED))
        try:
            open_input = self._inputs.open_input(request.run_id)
        except GameStateStoreError as error:
            return Failure(map_game_state_error(error))
        if open_input is not None and open_input.status is PlayerInputStatus.PENDING:
            return Failure(RunTurnInProgress("Gerade läuft ein Zug."))
        began = 0 if goal.started_at is None else goal.started_at.value
        narrations = tuple(
            turn.narration
            for turn in state.story.turns
            if turn.sequence.value > began
        )[-_MAX_TURNS:]
        if not narrations:
            return Failure(GoalError(GoalErrorKind.NOTHING_TO_CHECK))
        labels = {entity.id: entity.label for entity in state.world.active_entities}
        return Success(
            CheckMainQuestRequest(
                narrations,
                goal.title,
                goal.description,
                tuple(
                    labels[item] for item in goal.owner_entity_ids if item in labels
                ),
                state.configuration,
            )
        )

    def _store(
        self,
        request: GoalRequest,
        loaded: LoadedGoal,
        verdict: MainQuestVerdict,
    ) -> OperationResult[RecheckedMainQuest, GameStateOperationError]:
        try:
            current = self._state_reader.load_state(request.run_id)
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        if current.revision != request.base_revision:
            return Failure(
                RunConflict("Der Spielstand hat sich inzwischen geändert.")
            )
        unchanged = Success(RecheckedMainQuest(MainQuestOutcome.OPEN, None, current))
        if verdict.outcome is MainQuestOutcome.OPEN:
            return unchanged
        # The quest ends with the latest turn; there is one, or nothing was read.
        approved = self._approve.apply(
            ApproveGoalsRequest(
                loaded.state.world,
                MainQuestCandidate(
                    MainQuestEnd(loaded.goal.id, verdict.outcome, verdict.quote)
                ),
                ProposalOrigin.TURN,
                StorySequence(loaded.state.story.current_turn_sequence),
            )
        ).data
        if not approved.operations:
            return unchanged
        try:
            changes = ApprovedChangeSet(
                self._new_id(),
                request.base_revision,
                tuple(item.operation for item in approved.operations),
            )
            state = self._writer.commit_changes(
                StateChangePersistenceRequest(request.run_id, changes)
            )
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(RecheckedMainQuest(verdict.outcome, verdict.quote, state))


__all__ = ["RecheckMainQuest", "RecheckedMainQuest"]
