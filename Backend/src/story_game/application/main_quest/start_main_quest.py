"""Start a main quest the user took over from a proposal (story-turn rule 9)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.initialization_models import ProposedStage
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import (
    load_member_quests,
    open_main_quest,
)
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    GameStateStoreError,
    StateChangeWriter,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import (
    MAX_GOAL_STAGES,
    ActorRole,
    AddGoal,
    ApprovedChangeSet,
    DomainError,
    GameState,
    Goal,
    GoalKind,
    GoalStage,
    GoalStatus,
    StableId,
    StateRevision,
    StorySequence,
    ValidationError,
)


@dataclass(frozen=True, slots=True)
class StartMainQuestRequest:
    run_id: StableId
    initiator: RunInitiator
    base_revision: StateRevision
    title: str
    description: str
    stages: tuple[ProposedStage, ...]
    """All of them; none is counted yet."""


class StartMainQuest:
    """Leaf: a new open main quest, as a revision without a turn.

    It belongs to every active player character and begins with the latest
    turn; before the first one it counts as since the opening. Whether the text
    stems from a proposal is not checked, the user may change it anyway.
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
        self, request: StartMainQuestRequest
    ) -> OperationResult[GameState, GameStateOperationError | GoalError]:
        loaded = load_member_quests(
            self._run_reader,
            self._state_reader,
            request.run_id,
            request.initiator,
            request.base_revision,
        )
        if isinstance(loaded, Failure):
            return loaded
        state = loaded.data
        if open_main_quest(state.world) is not None:
            return Failure(GoalError(GoalErrorKind.MAIN_QUEST_ALREADY_OPEN))
        stages = _stages(request.stages)
        if stages is None:
            return Failure(GoalError(GoalErrorKind.GOAL_STAGES_INVALID))
        latest = state.story.current_turn_sequence
        players = tuple(
            entity.id
            for entity in state.world.active_entities
            if entity.actor is not None and entity.actor.role is ActorRole.PLAYER
        )
        try:
            quest = Goal(
                self._new_id(),
                GoalKind.MAIN,
                request.title,
                request.description,
                GoalStatus.OPEN,
                players,
                started_at=StorySequence(latest) if latest else None,
                stages=stages,
            )
            changes = ApprovedChangeSet(
                self._new_id(), request.base_revision, (AddGoal(quest),)
            )
            return Success(
                self._writer.commit_changes(
                    StateChangePersistenceRequest(request.run_id, changes)
                )
            )
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))


def _stages(proposed: tuple[ProposedStage, ...]) -> tuple[GoalStage, ...] | None:
    """``None`` when the stages are not possible."""
    if not 1 <= len(proposed) <= MAX_GOAL_STAGES:
        return None
    try:
        return tuple(GoalStage(stage.text, stage.target) for stage in proposed)
    except ValidationError:
        return None


__all__ = ["StartMainQuest", "StartMainQuestRequest"]
