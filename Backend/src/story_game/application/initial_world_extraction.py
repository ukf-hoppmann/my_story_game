"""Ask the model which world the opening prose establishes (candidate only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Callable

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.story_initialization import default_run_title
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ModelCallFailed,
    NullDiagnosticsLog,
)
from story_game.application.initialization_errors import (
    StoryInitializationError,
    StoryInitializationErrorKind,
    StoryInitializationStage,
    extraction_model_failure,
)
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.initialization_policy import validate_initialization_choices
from story_game.application.llm import (
    CandidateSceneReference,
    GenerationConfigurationResolver,
    GenerationTask,
    InitialExtractionPromptSelectionResolver,
    InitialWorldExtractionPort,
    InitialWorldExtractionRequest,
    LLMGenerationCall,
    TurnChangeCandidate,
)
from story_game.domain import GameConfiguration, StoryState


@dataclass(frozen=True, slots=True)
class ExtractInitialWorldStateRequest:
    """Input for extraction after opening prose has been generated."""

    configuration: GameConfiguration
    story_state: StoryState
    controllable_characters: tuple[ControllableCharacterSeed, ...] = ()


@dataclass(frozen=True, slots=True)
class InitialWorldExtraction:
    """The untrusted candidate and a non-canonical title suggestion.

    The candidate becomes a WorldState only through ``ApproveInitialWorld``.
    """

    candidate: TurnChangeCandidate
    suggested_title: str


class ExtractInitialWorldState:
    """Extract the initial world candidate; approval is a separate step."""

    def __init__(
        self,
        prompt_resolver: InitialExtractionPromptSelectionResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        extractor: InitialWorldExtractionPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._extractor = extractor
        self._diagnostics = diagnostics
        self._now = now

    def apply(
        self, request: ExtractInitialWorldStateRequest
    ) -> OperationResult[InitialWorldExtraction, StoryInitializationError]:
        invalid = validate_initialization_choices(
            request.configuration,
            request.controllable_characters,
            StoryInitializationStage.WORLD_EXTRACTION,
        )
        if invalid is not None:
            return Failure(invalid)
        initialization = request.story_state.initialization
        if initialization is None:
            return Failure(
                StoryInitializationError(
                    StoryInitializationErrorKind.INVALID_CONFIGURATION,
                    StoryInitializationStage.WORLD_EXTRACTION,
                    "Die WorldState-Initialisierung benötigt eine fertige Eröffnungsprosa.",
                )
            )
        try:
            selection = self._prompt_resolver.resolve(
                request.configuration.prompt_package_id,
                request.configuration.prompt_package_version,
            )
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.EXTRACTION
            )
            if isinstance(generation, Failure):
                return Failure(extraction_model_failure(generation.error))
            call = LLMGenerationCall(
                model_selection=generation.data.model_selection,
                generation_options=generation.data.generation_options,
                request=InitialWorldExtractionRequest(
                    system_prompts=(
                        selection.task.text,
                        *(directive.text for directive in selection.directives),
                    ),
                    opening_narration=initialization.narration,
                    language=request.configuration.language,
                    perspective=request.configuration.prompt_profile.perspective,
                    control_mode=request.configuration.prompt_profile.control_mode,
                ),
            )
            trace_prompt_origin(
                self._diagnostics,
                task="initial_world_extraction",
                configuration=request.configuration,
                prompt_ids=(selection.task.id,),
                directive_ids=tuple(directive.id for directive in selection.directives),
                sections={
                    "system": "\n".join(call.request.system_prompts),
                    "narration": call.request.opening_narration,
                },
            )
            self._diagnostics.trace(
                "extract_initial_world_state.call",
                content=self._diagnostics.content(
                    "extract_initial_world_state.call",
                    system_prompts=call.request.system_prompts,
                    opening_narration=call.request.opening_narration,
                ),
            )
            extracted = self._extractor.extract(call)
        except (KeyError, ValueError) as error:
            return Failure(
                StoryInitializationError(
                    StoryInitializationErrorKind.INVALID_CONFIGURATION,
                    StoryInitializationStage.WORLD_EXTRACTION,
                    str(error),
                )
            )
        if isinstance(extracted, Failure):
            self._diagnostics.record(
                ModelCallFailed(task="initial_world_extraction", error=extracted.error)
            )
            return Failure(extraction_model_failure(extracted.error))
        self._diagnostics.trace(
            "extract_initial_world_state.candidate",
            content=self._diagnostics.content(
                "extract_initial_world_state.candidate", candidate=extracted.data
            ),
        )
        return Success(
            InitialWorldExtraction(
                candidate=TurnChangeCandidate(
                    new_entities=extracted.data.entities,
                    added_links=extracted.data.links,
                    added_facts=extracted.data.facts,
                    scene=tuple(
                        CandidateSceneReference(ref)
                        for ref in extracted.data.scene_refs
                    ),
                ),
                suggested_title=(
                    extracted.data.suggested_title.strip()
                    or default_run_title(self._now())
                ),
            )
        )
