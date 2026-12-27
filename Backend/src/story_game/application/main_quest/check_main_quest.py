"""Ask what the narration does to the open main quest (llm-integration §6d)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ModelCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    MainQuestCheckPort,
    MainQuestCheckRequest,
    MainQuestPromptResolver,
    MainQuestStageState,
    MainQuestVerdict,
)
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
    story_model_failure,
)
from story_game.domain import GameConfiguration, GoalStage


@dataclass(frozen=True, slots=True)
class CheckMainQuestRequest:
    """The quest and the narration it is checked against."""

    narrations: tuple[str, ...]
    """In a turn exactly the new narration."""
    title: str
    description: str
    stages: tuple[GoalStage, ...]
    owners: tuple[str, ...]
    """Names of the characters the quest belongs to."""
    configuration: GameConfiguration

    def __post_init__(self) -> None:
        if not self.narrations:
            raise ValueError("Das Prüfen einer Quest braucht eine Erzählung")


class CheckMainQuest:
    """One call with the extraction model; no retry, nothing is written.

    Whether the quote really stands in the narration is only logged: the
    approval decides about the end, not this comparison.
    """

    def __init__(
        self,
        prompt_resolver: MainQuestPromptResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        checker: MainQuestCheckPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._checker = checker
        self._diagnostics = diagnostics

    def apply(
        self, request: CheckMainQuestRequest
    ) -> OperationResult[MainQuestVerdict, StoryTurnError]:
        try:
            task = self._prompt_resolver.check(request.configuration)
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.EXTRACTION
            )
            if isinstance(generation, Failure):
                return Failure(story_model_failure(generation.error))
            call = LLMGenerationCall(
                model_selection=generation.data.model_selection,
                generation_options=generation.data.generation_options,
                request=MainQuestCheckRequest(
                    system_prompts=(task.text,),
                    narrations=request.narrations,
                    title=request.title,
                    description=request.description,
                    owners=request.owners,
                    language=request.configuration.language,
                    stages=tuple(
                        MainQuestStageState(
                            stage.text,
                            stage.target,
                            tuple(entry.name for entry in stage.entries),
                        )
                        for stage in request.stages
                    ),
                ),
            )
        except (KeyError, ValueError) as error:
            return Failure(
                StoryTurnError(StoryTurnErrorKind.INVALID_CONFIGURATION, str(error))
            )

        trace_prompt_origin(
            self._diagnostics,
            task="check_main_quest",
            configuration=request.configuration,
            prompt_ids=(task.id,),
            directive_ids=(),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "narration": "".join(call.request.narrations),
            },
        )
        self._diagnostics.trace(
            "check_main_quest.call", narration_count=len(call.request.narrations)
        )
        checked = self._checker.check(call)
        if isinstance(checked, Failure):
            self._diagnostics.record(
                ModelCallFailed(task="main_quest_check", error=checked.error)
            )
            return Failure(story_model_failure(checked.error))
        verdict = checked.data

        def told(quote: str | None) -> bool:
            return quote is not None and any(
                quote in item for item in call.request.narrations
            )

        self._diagnostics.trace(
            "check_main_quest.result",
            content=self._diagnostics.content(
                "check_main_quest.result",
                quote=verdict.quote,
                achieved=verdict.achieved,
            ),
            outcome=verdict.outcome,
            has_quote=verdict.quote is not None,
            quote_in_narration=told(verdict.quote),
            achieved_count=len(verdict.achieved),
            achieved_in_narration=sum(told(item.quote) for item in verdict.achieved),
        )
        return Success(verdict)


__all__ = ["CheckMainQuest", "CheckMainQuestRequest"]
