"""Derive a new main quest from what happened so far (llm-integration §6d)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ModelCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import (
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    MainQuestDerivationPort,
    MainQuestDerivationRequest,
    MainQuestPromptResolver,
)
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.story_prompt_sections import (
    configuration_text,
    story_history_text,
)
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
    story_model_failure,
)
from story_game.domain import (
    GameConfiguration,
    Goal,
    GoalStatus,
    StorySummarySegment,
    StoryTurn,
)

_ENDED_NAMES = {
    GoalStatus.COMPLETED: "erledigt",
    GoalStatus.FAILED: "gescheitert",
    GoalStatus.ABANDONED: "aufgegeben",
}


@dataclass(frozen=True, slots=True)
class DeriveMainQuestRequest:
    """The story as the narration prompt carries it, plus the latest narration.

    The world is not part of it.
    """

    configuration: GameConfiguration
    initial_prompt: str
    summaries: tuple[StorySummarySegment, ...]
    recent_turns: tuple[StoryTurn, ...]
    narration: str
    player_characters: tuple[str, ...]
    """Names of the player characters the quest will belong to."""
    ended_quests: tuple[Goal, ...]
    """The main quests that have ended, so none is repeated."""
    rejected_titles: tuple[str, ...] = ()
    """Proposals the user just turned down; listed with the ended quests."""


class DeriveMainQuest:
    """One call with the story model; no retry, nothing is written."""

    def __init__(
        self,
        prompt_resolver: MainQuestPromptResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        deriver: MainQuestDerivationPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._deriver = deriver
        self._diagnostics = diagnostics

    def apply(
        self, request: DeriveMainQuestRequest
    ) -> OperationResult[ProposedMainQuest, StoryTurnError]:
        try:
            selection = self._prompt_resolver.derivation(request.configuration)
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.STORY
            )
            if isinstance(generation, Failure):
                return Failure(story_model_failure(generation.error))
            call = LLMGenerationCall(
                model_selection=generation.data.model_selection,
                generation_options=generation.data.generation_options,
                request=MainQuestDerivationRequest(
                    system_prompts=(selection.task.text,),
                    configuration=configuration_text(selection),
                    initial_prompt=request.initial_prompt,
                    story_state=story_history_text(
                        request.summaries, request.recent_turns
                    ),
                    narration=request.narration,
                    player_characters=request.player_characters,
                    ended_quests=(
                        *(
                            f"{goal.title} ({_ENDED_NAMES[goal.status]})"
                            for goal in request.ended_quests
                        ),
                        *(f"{title} (abgelehnt)" for title in request.rejected_titles),
                    ),
                ),
            )
        except (KeyError, ValueError) as error:
            return Failure(
                StoryTurnError(StoryTurnErrorKind.INVALID_CONFIGURATION, str(error))
            )

        trace_prompt_origin(
            self._diagnostics,
            task="derive_main_quest",
            configuration=request.configuration,
            prompt_ids=(selection.task.id,),
            directive_ids=(),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "configuration": call.request.configuration,
                "story": call.request.story_state,
                "narration": call.request.narration,
            },
        )
        self._diagnostics.trace(
            "derive_main_quest.call",
            ended_quest_count=len(call.request.ended_quests),
        )
        derived = self._deriver.derive(call)
        if isinstance(derived, Failure):
            self._diagnostics.record(
                ModelCallFailed(task="main_quest_next", error=derived.error)
            )
            return Failure(story_model_failure(derived.error))
        self._diagnostics.trace(
            "derive_main_quest.result",
            content=self._diagnostics.content(
                "derive_main_quest.result",
                title=derived.data.title,
                description=derived.data.description,
                stages=derived.data.stages,
            ),
        )
        return Success(derived.data)


__all__ = ["DeriveMainQuest", "DeriveMainQuestRequest"]
