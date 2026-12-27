"""Ask whether a turn ends the open main quest."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    MainQuestCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    MainQuestCheckPort,
    MainQuestOutcome,
    MainQuestPromptResolver,
)
from story_game.application.main_quest.check_main_quest import (
    CheckMainQuest,
    CheckMainQuestRequest,
)
from story_game.application.main_quest.goal_access import open_main_quest
from story_game.application.main_quest.models import (
    Achieved,
    MainQuestCandidate,
    MainQuestCheck,
)
from story_game.application.story_turn_errors import StoryTurnError
from story_game.domain import GameState


@dataclass(frozen=True, slots=True)
class FollowMainQuestRequest:
    """The state before the turn and the new narration."""

    game_state: GameState
    narration: str


class FollowMainQuest:
    """The main quest of one turn: check the open one, tried a second time.

    Without an open quest nothing is asked; a new one is only started by the
    user. A call that fails twice leaves the candidate empty and is logged, so
    this operation never fails a turn. The check travels along whether or not it
    ends the quest; the approval counts it and reports what it drops.
    """

    def __init__(
        self,
        check: CheckMainQuest,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._check = check
        self._diagnostics = diagnostics

    def apply(
        self, request: FollowMainQuestRequest
    ) -> OperationResult[MainQuestCandidate, StoryTurnError]:
        state = request.game_state
        quest = open_main_quest(state.world)
        if quest is None:
            return Success(MainQuestCandidate())
        labels = {entity.id: entity.label for entity in state.world.active_entities}
        prepared = CheckMainQuestRequest(
            (request.narration,),
            quest.title,
            quest.description,
            quest.stages,
            tuple(labels[item] for item in quest.owner_entity_ids if item in labels),
            state.configuration,
        )
        checked = self._check.apply(prepared)
        if isinstance(checked, Failure):
            checked = self._check.apply(prepared)
        if isinstance(checked, Failure):
            self._diagnostics.record(
                MainQuestCallFailed(
                    call="main_quest_check", error_kind=checked.error.kind.value
                )
            )
            return Success(MainQuestCandidate())
        verdict = checked.data
        if verdict.outcome is MainQuestOutcome.OPEN and not verdict.achieved:
            return Success(MainQuestCandidate())
        return Success(
            MainQuestCandidate(
                MainQuestCheck(
                    quest.id,
                    tuple(
                        Achieved(item.quote, item.stage, item.name)
                        for item in verdict.achieved
                    ),
                    verdict.outcome is MainQuestOutcome.FAILED,
                    verdict.quote,
                )
            )
        )


def build_follow_main_quest(
    prompt_resolver: MainQuestPromptResolver,
    generation_configuration_resolver: GenerationConfigurationResolver,
    checker: MainQuestCheckPort,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
) -> FollowMainQuest:
    """Wire the check of a turn."""
    return FollowMainQuest(
        CheckMainQuest(
            prompt_resolver, generation_configuration_resolver, checker, diagnostics
        ),
        diagnostics,
    )


__all__ = ["FollowMainQuest", "FollowMainQuestRequest", "build_follow_main_quest"]
