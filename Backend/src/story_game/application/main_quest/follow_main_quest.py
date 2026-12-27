"""Check the open main quest and derive the next one when none stays open."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TypeVar

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    MainQuestCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    MainQuestCheckPort,
    MainQuestDerivationPort,
    MainQuestOutcome,
    MainQuestPromptResolver,
)
from story_game.application.main_quest.check_main_quest import (
    CheckMainQuest,
    CheckMainQuestRequest,
)
from story_game.application.main_quest.derive_main_quest import (
    DeriveMainQuest,
    DeriveMainQuestRequest,
)
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.application.story_turn_errors import StoryTurnError
from story_game.domain import (
    ActorRole,
    GameState,
    Goal,
    GoalKind,
    GoalStageEntry,
    GoalStatus,
    StorySequence,
    StorySummarySegment,
    StoryTurn,
)

DataT = TypeVar("DataT")

_ENDED_STATUS = {
    MainQuestOutcome.COMPLETED: GoalStatus.COMPLETED,
    MainQuestOutcome.FAILED: GoalStatus.FAILED,
}


def _ended(goal: Goal, outcome: MainQuestOutcome, turn: StorySequence) -> Goal:
    stages = goal.stages
    if outcome is MainQuestOutcome.COMPLETED:
        stages = tuple(
            replace(stage, entries=(GoalStageEntry(stage.text, turn),))
            for stage in stages
        )
    return replace(goal, status=_ENDED_STATUS[outcome], ended_at=turn, stages=stages)


@dataclass(frozen=True, slots=True)
class FollowMainQuestRequest:
    """The state before the turn, the story as narrated and the new narration."""

    game_state: GameState
    summaries: tuple[StorySummarySegment, ...]
    recent_turns: tuple[StoryTurn, ...]
    narration: str


class FollowMainQuest:
    """Composite of one turn: check the open quest, then derive if none is left.

    Each call is tried a second time. A call that fails twice costs its part of
    the candidate only, so this operation never fails a turn. An end without a
    quote leaves the quest open here; it travels along so that the approval
    reports it.
    """

    def __init__(
        self,
        check: CheckMainQuest,
        derive: DeriveMainQuest,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._check = check
        self._derive = derive
        self._diagnostics = diagnostics

    def apply(
        self, request: FollowMainQuestRequest
    ) -> OperationResult[MainQuestCandidate, StoryTurnError]:
        state = request.game_state
        quests = tuple(
            goal for goal in state.world.goals if goal.kind is GoalKind.MAIN
        )
        open_quest = next(
            (goal for goal in quests if goal.status is GoalStatus.OPEN), None
        )
        end: MainQuestEnd | None = None
        if open_quest is not None:
            verdict = self._twice(
                "main_quest_check",
                lambda: self._check.apply(self._check_request(request, open_quest)),
            )
            if verdict is None or verdict.outcome is MainQuestOutcome.OPEN:
                return Success(MainQuestCandidate())
            end = MainQuestEnd(open_quest.id, verdict.outcome, verdict.quote)
            if verdict.quote is None:
                return Success(MainQuestCandidate(end))

        proposed = self._twice(
            "main_quest_next",
            lambda: self._derive.apply(self._derive_request(request, quests, end)),
        )
        return Success(MainQuestCandidate(end, proposed))

    def _twice(
        self, call: str, run: Callable[[], OperationResult[DataT, StoryTurnError]]
    ) -> DataT | None:
        result = run()
        if isinstance(result, Failure):
            result = run()
        if isinstance(result, Failure):
            self._diagnostics.record(
                MainQuestCallFailed(call=call, error_kind=result.error.kind.value)
            )
            return None
        return result.data

    def _check_request(
        self, request: FollowMainQuestRequest, quest: Goal
    ) -> CheckMainQuestRequest:
        labels = {
            entity.id: entity.label
            for entity in request.game_state.world.active_entities
        }
        return CheckMainQuestRequest(
            (request.narration,),
            quest.title,
            quest.description,
            tuple(labels[item] for item in quest.owner_entity_ids if item in labels),
            request.game_state.configuration,
        )

    def _derive_request(
        self,
        request: FollowMainQuestRequest,
        quests: tuple[Goal, ...],
        end: MainQuestEnd | None,
    ) -> DeriveMainQuestRequest:
        state = request.game_state
        if end is not None:
            # The quest that ends with this turn belongs to the ended ones.
            turn = StorySequence(state.story.current_turn_sequence + 1)
            quests = tuple(
                _ended(goal, end.outcome, turn) if goal.id == end.goal_id else goal
                for goal in quests
            )
        initialization = state.story.initialization
        return DeriveMainQuestRequest(
            configuration=state.configuration,
            initial_prompt="" if initialization is None else initialization.prompt,
            summaries=request.summaries,
            recent_turns=request.recent_turns,
            narration=request.narration,
            player_characters=tuple(
                entity.label
                for entity in state.world.active_entities
                if entity.actor is not None and entity.actor.role is ActorRole.PLAYER
            ),
            ended_quests=tuple(
                goal for goal in quests if goal.status is not GoalStatus.OPEN
            ),
        )


def build_follow_main_quest(
    prompt_resolver: MainQuestPromptResolver,
    generation_configuration_resolver: GenerationConfigurationResolver,
    checker: MainQuestCheckPort,
    deriver: MainQuestDerivationPort,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> FollowMainQuest:
    """Wire both calls with the same prompt source and model settings."""
    return FollowMainQuest(
        CheckMainQuest(
            prompt_resolver, generation_configuration_resolver, checker, diagnostics
        ),
        DeriveMainQuest(
            prompt_resolver, generation_configuration_resolver, deriver, diagnostics
        ),
        diagnostics,
    )


__all__ = ["FollowMainQuest", "FollowMainQuestRequest", "build_follow_main_quest"]
