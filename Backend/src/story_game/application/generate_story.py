"""Turn one selected turn context into the next piece of story prose."""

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
    StoryGenerationData,
    StoryGenerationPort,
    StoryGenerationRequest,
    StoryPromptSelectionResolver,
)
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.story_prompt_sections import (
    configuration_text,
    story_state_text,
    world_state_text,
)
from story_game.application.story_turn_context_models import SelectedStoryTurnContext
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
    story_model_failure,
)
from story_game.domain import GameConfiguration, GoalKind, GoalStatus


@dataclass(frozen=True, slots=True)
class GenerateStoryRequest:
    """The already selected slice plus what the player just did, if anything.

    The configuration travels alongside the context because resolving the
    prompt needs the package reference, which the context does not carry.
    """

    context: SelectedStoryTurnContext
    configuration: GameConfiguration
    player_input: str | None
    """``None`` lets the story continue without a player input."""

    def __post_init__(self) -> None:
        if self.player_input is None:
            return
        player_input = self.player_input.strip()
        if not player_input:
            raise ValueError("Die Spielereingabe darf nicht leer sein")
        object.__setattr__(self, "player_input", player_input)


class GenerateStory:
    """Prepare the story boundary and invoke the configured story model.

    Reads and writes no canonical state and never retries: an expected model
    failure stays a visible typed failure for the surrounding workflow.
    """

    def __init__(
        self,
        prompt_resolver: StoryPromptSelectionResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        generator: StoryGenerationPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._generator = generator
        self._diagnostics = diagnostics

    def apply(
        self, request: GenerateStoryRequest
    ) -> OperationResult[StoryGenerationData, StoryTurnError]:
        self._diagnostics.trace(
            "generate_story.request",
            content=self._diagnostics.content(
                "generate_story.request", player_input=request.player_input
            ),
        )
        try:
            selection = self._prompt_resolver.resolve(request.configuration)
            continuation = (
                self._prompt_resolver.continuation(request.configuration)
                if request.player_input is None
                else None
            )
            quest_task = (
                self._prompt_resolver.main_quest(request.configuration)
                if _has_open_main_quest(request.context)
                else None
            )
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.STORY
            )
            if isinstance(generation, Failure):
                return Failure(story_model_failure(generation.error))
            call = LLMGenerationCall(
                model_selection=generation.data.model_selection,
                generation_options=generation.data.generation_options,
                request=StoryGenerationRequest(
                    system_prompts=(
                        selection.task.text,
                        *(directive.text for directive in selection.directives),
                        *(() if quest_task is None else (quest_task.text,)),
                    ),
                    configuration=configuration_text(selection),
                    world_state=world_state_text(request.context),
                    story_state=story_state_text(request.context),
                    user_prompt=request.player_input,
                    continuation_instruction=(
                        None if continuation is None else continuation.text
                    ),
                ),
            )
        except (KeyError, ValueError) as error:
            return Failure(
                StoryTurnError(
                    StoryTurnErrorKind.INVALID_CONFIGURATION,
                    str(error),
                )
            )

        current = (
            {"input": call.request.current_text}
            if continuation is None
            else {"continue": call.request.current_text}
        )
        trace_prompt_origin(
            self._diagnostics,
            task="generate_story",
            configuration=request.configuration,
            prompt_ids=(selection.task.id,)
            + (() if continuation is None else (continuation.id,))
            + (() if quest_task is None else (quest_task.id,)),
            directive_ids=tuple(directive.id for directive in selection.directives),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "configuration": call.request.configuration,
                "world": call.request.world_state,
                "story": call.request.story_state,
                **current,
            },
        )
        self._diagnostics.trace(
            "generate_story.call",
            content=self._diagnostics.content(
                "generate_story.call",
                system_prompts=call.request.system_prompts,
                configuration=call.request.configuration,
                world_state=call.request.world_state,
                story_state=call.request.story_state,
                user_prompt=call.request.user_prompt,
                continuation_instruction=call.request.continuation_instruction,
            ),
            system_prompt_count=len(call.request.system_prompts),
        )
        generated = self._generator.generate(call)
        if isinstance(generated, Failure):
            self._diagnostics.record(ModelCallFailed(task="story", error=generated.error))
            return Failure(story_model_failure(generated.error))
        self._diagnostics.trace(
            "generate_story.result",
            content=self._diagnostics.content(
                "generate_story.result", text=generated.data.text
            ),
            text_chars=len(generated.data.text),
        )
        return Success(generated.data)


def _has_open_main_quest(context: SelectedStoryTurnContext) -> bool:
    return any(
        goal.kind is GoalKind.MAIN and goal.status is GoalStatus.OPEN
        for goal in context.goals
    )
