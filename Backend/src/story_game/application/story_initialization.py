"""Application operation for generating one transient initialized story state."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ModelCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
    model_failure,
)
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    ProposedMainQuest,
)
from story_game.application.initialization_policy import (
    player_character_is_open,
    validate_initialization_choices,
)
from story_game.application.llm import (
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    StoryInitializationPort,
    StoryInitializationPromptResolver,
    StoryInitializationRequest,
)
from story_game.application.story_prompt_sections import configuration_text
from story_game.domain import GameConfiguration, StoryInitialization, StoryState


_PLAYER_FROM_PREMISE = """Der Spieler hat keine eigene Figur angelegt. Mache die Hauptfigur des
Initialprompts zur Spielerfigur und behalte ihren Namen unverändert bei. Nennt
der Initialprompt mehrere Figuren, nimm die im Mittelpunkt stehende, im Zweifel
die zuerst genannte. Nennt er keinen Namen, gib ihr einen passenden. Lass ihren
Namen in der Eröffnung mindestens einmal fallen, auch in der Ich- oder
Du-Perspektive, etwa in einer Anrede."""


@dataclass(frozen=True, slots=True)
class GenerateInitialStoryStateRequest:
    """Input selected by the caller before any canonical game state exists."""

    configuration: GameConfiguration
    initial_prompt: str
    controllable_characters: tuple[ControllableCharacterSeed, ...] = ()

    def __post_init__(self) -> None:
        prompt = self.initial_prompt.strip()
        if not prompt:
            raise ValueError("Der Initialprompt darf nicht leer sein")
        object.__setattr__(self, "initial_prompt", prompt)


@dataclass(frozen=True, slots=True)
class GeneratedStoryOpening:
    """The transient opening StoryState plus non-canonical continuation choices.

    ``continuation_options`` are pure UI presentation data: kept alongside, never
    folded into ``story_state`` so they can never reach a persisted
    ``GameState``.
    """

    story_state: StoryState
    continuation_options: tuple[str, ...] = ()
    main_quest: ProposedMainQuest | None = None
    suggested_title: str = ""
    """A display suggestion, not canonical; ``default_run_title`` without one."""


def default_run_title(now: datetime) -> str:
    return f"Neue Geschichte – {now:%d.%m.%Y %H:%M}"


class GenerateInitialStoryState:
    """Create an opening StoryState without reading or writing canonical state."""

    def __init__(
        self,
        prompt_resolver: StoryInitializationPromptResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        generator: StoryInitializationPort,
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._generator = generator
        self._now = now
        self._diagnostics = diagnostics

    def apply(
        self,
        request: GenerateInitialStoryStateRequest,
    ) -> OperationResult[GeneratedStoryOpening, StoryInitializationError]:
        invalid = validate_initialization_choices(
            request.configuration,
            request.controllable_characters,
            StoryInitializationStage.STORY_GENERATION,
        )
        if invalid is not None:
            return Failure(invalid)
        try:
            selection = self._prompt_resolver.resolve(request.configuration)
            quest_task = (
                self._prompt_resolver.main_quest(request.configuration)
                if request.configuration.quests_enabled
                else None
            )
            generation_configuration = self._generation_configuration_resolver.resolve(
                GenerationTask.STORY
            )
            if isinstance(generation_configuration, Failure):
                return Failure(
                    model_failure(
                        StoryInitializationStage.STORY_GENERATION,
                        generation_configuration.error,
                    )
                )
            call = LLMGenerationCall(
                model_selection=generation_configuration.data.model_selection,
                generation_options=generation_configuration.data.generation_options,
                request=StoryInitializationRequest(
                    system_prompts=(
                        selection.task.text,
                        *(directive.text for directive in selection.directives),
                        *(() if quest_task is None else (quest_task.text,)),
                        *(
                            (_PLAYER_FROM_PREMISE,)
                            if player_character_is_open(
                                request.configuration,
                                request.controllable_characters,
                            )
                            else ()
                        ),
                    ),
                    configuration=configuration_text(selection),
                    initial_prompt=request.initial_prompt,
                    controllable_characters=request.controllable_characters,
                    main_quest_wanted=quest_task is not None,
                ),
            )
        except (KeyError, ValueError) as error:
            return Failure(
                StoryInitializationError(
                    StoryInitializationErrorKind.INVALID_CONFIGURATION,
                    StoryInitializationStage.STORY_GENERATION,
                    str(error),
                )
            )

        trace_prompt_origin(
            self._diagnostics,
            task="story_initialization",
            configuration=request.configuration,
            prompt_ids=(
                selection.task.id,
                *(() if quest_task is None else (quest_task.id,)),
            ),
            directive_ids=tuple(directive.id for directive in selection.directives),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "configuration": call.request.configuration,
                "input": call.request.initial_prompt,
            },
        )
        self._diagnostics.trace(
            "generate_initial_story_state.call",
            content=self._diagnostics.content(
                "generate_initial_story_state.call",
                system_prompts=call.request.system_prompts,
                configuration=call.request.configuration,
                initial_prompt=call.request.initial_prompt,
            ),
            system_prompt_count=len(call.request.system_prompts),
        )
        generated = self._generator.generate(call)
        if isinstance(generated, Failure):
            self._diagnostics.record(
                ModelCallFailed(task="story_initialization", error=generated.error)
            )
            return Failure(
                model_failure(
                    StoryInitializationStage.STORY_GENERATION,
                    generated.error,
                )
            )
        self._diagnostics.trace(
            "generate_initial_story_state.result",
            content=self._diagnostics.content(
                "generate_initial_story_state.result", text=generated.data.text
            ),
            text_chars=len(generated.data.text),
        )

        now = self._now()
        initialization = StoryInitialization(
            prompt=request.initial_prompt,
            narration=generated.data.text,
            completed_at=now,
        )
        return Success(
            GeneratedStoryOpening(
                StoryState(initialization=initialization),
                generated.data.continuation_options,
                generated.data.main_quest,
                generated.data.suggested_title or default_run_title(now),
            )
        )


