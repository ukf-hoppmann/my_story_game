"""Propose a new main quest for a running game (story-turn rule 9)."""

from __future__ import annotations

from dataclasses import dataclass, replace

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.initialization_models import (
    MAIN_QUEST_DESCRIPTION_MAX_LENGTH,
    MAIN_QUEST_STAGE_TEXT_MAX_LENGTH,
    MAIN_QUEST_TITLE_MAX_LENGTH,
    ProposedMainQuest,
    ProposedStage,
)
from story_game.application.main_quest.clip_text import clip_at_word
from story_game.application.main_quest.derive_main_quest import (
    DeriveMainQuest,
    DeriveMainQuestRequest,
)
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import (
    check_no_turn_running,
    load_member_quests,
    open_main_quest,
)
from story_game.application.ports import (
    GameRunReader,
    GameStateReader,
    PlayerInputStore,
)
from story_game.application.run_initiator import RunInitiator
from story_game.application.select_always_included import (
    SelectAlwaysIncluded,
    SelectAlwaysIncludedRequest,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_context_models import SelectionBudget
from story_game.application.story_turn_errors import StoryTurnError
from story_game.application.world_tracking import WorldTrackingPolicy
from story_game.domain import (
    ActorRole,
    GameState,
    GoalKind,
    GoalStatus,
    StableId,
    StateRevision,
)

ProposeMainQuestError = (
    GameStateOperationError | GoalError | StoryTurnError | ContextSelectionError
)


@dataclass(frozen=True, slots=True)
class ProposeMainQuestRequest:
    run_id: StableId
    initiator: RunInitiator
    base_revision: StateRevision
    rejected_titles: tuple[str, ...] = ()
    """Titles of the proposals the user just turned down."""


class ProposeMainQuest:
    """Ask the model for the next main quest; nothing is written.

    Every reason to refuse is checked before the model call, and no database
    transaction is open while the model answers. The call is tried a second
    time. The context is the one the turn would have had: the latest section is
    the narration, the ones before are selected like the frame of a turn.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        state_reader: GameStateReader,
        inputs: PlayerInputStore,
        world_tracking: WorldTrackingPolicy,
        select_frame: SelectAlwaysIncluded,
        derive: DeriveMainQuest,
        budget: SelectionBudget = SelectionBudget(),
    ) -> None:
        self._run_reader = run_reader
        self._state_reader = state_reader
        self._inputs = inputs
        self._world_tracking = world_tracking
        self._select_frame = select_frame
        self._derive = derive
        self._budget = budget

    def apply(
        self, request: ProposeMainQuestRequest
    ) -> OperationResult[ProposedMainQuest, ProposeMainQuestError]:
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
        if not self._world_tracking.extraction_enabled():
            return Failure(GoalError(GoalErrorKind.WORLD_TRACKING_DISABLED))
        free = check_no_turn_running(self._inputs, request.run_id)
        if isinstance(free, Failure):
            return free
        prepared = self._derive_request(state, request.rejected_titles)
        if isinstance(prepared, Failure):
            return prepared
        derived = self._derive.apply(prepared.data)
        if isinstance(derived, Failure):
            derived = self._derive.apply(prepared.data)
        if isinstance(derived, Failure):
            return derived
        return Success(
            ProposedMainQuest(
                clip_at_word(derived.data.title, MAIN_QUEST_TITLE_MAX_LENGTH),
                clip_at_word(
                    derived.data.description, MAIN_QUEST_DESCRIPTION_MAX_LENGTH
                ),
                tuple(
                    ProposedStage(
                        clip_at_word(stage.text, MAIN_QUEST_STAGE_TEXT_MAX_LENGTH),
                        stage.target,
                    )
                    for stage in derived.data.stages
                ),
            )
        )

    def _derive_request(
        self, state: GameState, rejected_titles: tuple[str, ...]
    ) -> OperationResult[DeriveMainQuestRequest, ContextSelectionError]:
        # The latest turn goes as the narration, so one more is selected and it
        # is left out of the recent turns again.
        frame = self._select_frame.apply(
            SelectAlwaysIncludedRequest(
                state,
                (),
                replace(
                    self._budget,
                    recent_turn_count=self._budget.recent_turn_count + 1,
                    max_recent_turn_count=self._budget.max_recent_turn_count + 1,
                ),
            )
        )
        if isinstance(frame, Failure):
            return frame
        turns = state.story.turns
        initialization = state.story.initialization
        if turns:
            narration = turns[-1].narration
        else:
            narration = "" if initialization is None else initialization.narration
        return Success(
            DeriveMainQuestRequest(
                configuration=state.configuration,
                initial_prompt=""
                if initialization is None
                else initialization.prompt,
                summaries=frame.data.summaries,
                recent_turns=frame.data.recent_turns[:-1],
                narration=narration,
                player_characters=tuple(
                    entity.label
                    for entity in state.world.active_entities
                    if entity.actor is not None
                    and entity.actor.role is ActorRole.PLAYER
                ),
                ended_quests=tuple(
                    goal
                    for goal in state.world.goals
                    if goal.kind is GoalKind.MAIN
                    and goal.status is not GoalStatus.OPEN
                ),
                rejected_titles=rejected_titles,
            )
        )


__all__ = ["ProposeMainQuest", "ProposeMainQuestRequest"]
