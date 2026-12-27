"""„Noch mal prüfen“: the open quest against the turns since it began."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import ProposalOrigin
from story_game.application.extraction_trace import normalize_quote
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
from story_game.application.main_quest.models import (
    Achieved,
    MainQuestCandidate,
    MainQuestCheck,
)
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
    StoryTurn,
)

_MAX_TURNS = 20


@dataclass(frozen=True, slots=True)
class CountedEntry:
    """Something the repeated check counted."""

    stage: int
    """Position of the stage, from 0."""
    name: str
    turn: int
    quote: str


@dataclass(frozen=True, slots=True)
class RecheckedMainQuest:
    outcome: MainQuestOutcome
    quote: str | None
    """The sentence that shows the failure or the last new entry of a completed
    quest; ``None`` while it stays open."""
    state: GameState
    """A new revision when something was counted or the quest ended."""
    counted: tuple[CountedEntry, ...] = ()


class RecheckMainQuest:
    """Ask the model once more; what it finds passes the approval of the goals.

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

    def _turns_since(self, loaded: LoadedGoal) -> tuple[StoryTurn, ...]:
        began = loaded.goal.started_at
        first = 0 if began is None else began.value
        return tuple(
            turn
            for turn in loaded.state.story.turns
            if turn.sequence.value > first
        )[-_MAX_TURNS:]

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
        narrations = tuple(turn.narration for turn in self._turns_since(loaded))
        if not narrations:
            return Failure(GoalError(GoalErrorKind.NOTHING_TO_CHECK))
        labels = {entity.id: entity.label for entity in state.world.active_entities}
        return Success(
            CheckMainQuestRequest(
                narrations,
                goal.title,
                goal.description,
                goal.stages,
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
        failed = verdict.outcome is MainQuestOutcome.FAILED
        if not failed and not verdict.achieved:
            return unchanged
        turns = self._turns_since(loaded)
        # The quest ends with the latest turn; there is one, or nothing was read.
        approved = self._approve.apply(
            ApproveGoalsRequest(
                loaded.state.world,
                MainQuestCandidate(
                    MainQuestCheck(
                        loaded.goal.id,
                        tuple(
                            Achieved(
                                item.quote,
                                item.stage,
                                item.name,
                                _turn_of(item.quote, turns),
                            )
                            for item in verdict.achieved
                        ),
                        failed,
                        verdict.quote,
                    )
                ),
                ProposalOrigin.TURN,
                StorySequence(loaded.state.story.current_turn_sequence),
                one_per_stage=False,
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
        counted = tuple(
            CountedEntry(
                item.stage, item.entry.name, item.entry.counted_at.value, item.quote
            )
            for item in approved.counted
        )
        status = state.world.goal(loaded.goal.id).status
        if status is GoalStatus.FAILED:
            outcome, quote = MainQuestOutcome.FAILED, verdict.quote
        elif status is GoalStatus.COMPLETED:
            outcome, quote = MainQuestOutcome.COMPLETED, counted[-1].quote
        else:
            outcome, quote = MainQuestOutcome.OPEN, None
        return Success(RecheckedMainQuest(outcome, quote, state, counted))


def _turn_of(quote: str | None, turns: tuple[StoryTurn, ...]) -> StorySequence:
    """The turn whose narration holds the quote, else the latest one."""
    key = normalize_quote(quote or "")
    for turn in turns:
        if key and key in normalize_quote(turn.narration):
            return turn.sequence
    return turns[-1].sequence


__all__ = ["CountedEntry", "RecheckMainQuest", "RecheckedMainQuest"]
