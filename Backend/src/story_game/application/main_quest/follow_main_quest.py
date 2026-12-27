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
from story_game.application.main_quest.count_achieved import judge_check
from story_game.application.main_quest.models import (
    Achieved,
    MainQuestCandidate,
    MainQuestCheck,
)
from story_game.application.story_turn_errors import StoryTurnError
from story_game.domain import (
    ActorRole,
    GameState,
    Goal,
    GoalKind,
    GoalStatus,
    StorySequence,
    StorySummarySegment,
    StoryTurn,
)

DataT = TypeVar("DataT")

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
    the candidate only, so this operation never fails a turn. The check travels
    along whether or not it ends the quest; the approval counts it and reports
    what it drops.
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
        check: MainQuestCheck | None = None
        ending: Goal | None = None
        """The open quest as it is stored if this turn ends it."""
        if open_quest is not None:
            verdict = self._twice(
                "main_quest_check",
                lambda: self._check.apply(self._check_request(request, open_quest)),
            )
            if verdict is None or (
                verdict.outcome is MainQuestOutcome.OPEN and not verdict.achieved
            ):
                return Success(MainQuestCandidate())
            check = MainQuestCheck(
                open_quest.id,
                tuple(
                    Achieved(item.quote, item.stage, item.name)
                    for item in verdict.achieved
                ),
                verdict.outcome is MainQuestOutcome.FAILED,
                verdict.quote,
            )
            turn = StorySequence(state.story.current_turn_sequence + 1)
            judged = judge_check(open_quest.stages, check, turn, one_per_stage=True)
            if judged.status is None:
                return Success(MainQuestCandidate(check))
            ending = replace(
                open_quest, status=judged.status, ended_at=turn, stages=judged.stages
            )

        proposed = self._twice(
            "main_quest_next",
            lambda: self._derive.apply(self._derive_request(request, quests, ending)),
        )
        return Success(MainQuestCandidate(check, proposed))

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
            quest.stages,
            tuple(labels[item] for item in quest.owner_entity_ids if item in labels),
            request.game_state.configuration,
        )

    def _derive_request(
        self,
        request: FollowMainQuestRequest,
        quests: tuple[Goal, ...],
        ending: Goal | None,
    ) -> DeriveMainQuestRequest:
        state = request.game_state
        if ending is not None:
            # The quest that ends with this turn belongs to the ended ones.
            quests = tuple(ending if goal.id == ending.id else goal for goal in quests)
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
