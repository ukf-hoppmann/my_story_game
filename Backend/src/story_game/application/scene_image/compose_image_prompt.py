"""Write the detailed image prompt and, when refining, its compact variant."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.image_catalog import PromptStyle
from story_game.application.llm import (
    CompactImagePromptPort,
    CompactImagePromptRequest,
    CompactImagePromptResolver,
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    SceneImagePromptPort,
    SceneImageGenreStyleResolver,
    SceneImagePromptRequest,
    SceneImagePromptResolver,
)
from story_game.application.llm.contracts import GenerationConfiguration

from .errors import SceneImageError, SceneImageErrorKind
from .models import SceneImageJob
from .prompt_sections import apply_trigger_words, compose_system_prompts, limit_words


@dataclass(frozen=True, slots=True)
class WriteDetailedImagePromptRequest:
    job: SceneImageJob
    instructions: tuple[str, ...]
    generation: GenerationConfiguration


@dataclass(frozen=True, slots=True)
class CompactDetailedPromptRequest:
    prompt: str
    instructions: tuple[str, ...]
    generation: GenerationConfiguration


@dataclass(frozen=True, slots=True)
class ComposeImagePromptRequest:
    job: SceneImageJob


@dataclass(frozen=True, slots=True)
class ComposedImagePrompts:
    """The prompt for the main render and, only when refining, the compact one."""

    prompt: str
    compact_prompt: str | None


class WriteDetailedImagePrompt:
    """Leaf: one model call that turns the recent turns into an image prompt."""

    def __init__(
        self,
        prompt_writer: SceneImagePromptPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_writer = prompt_writer
        self._diagnostics = diagnostics

    def apply(
        self, request: WriteDetailedImagePromptRequest
    ) -> OperationResult[str, SceneImageError]:
        job = request.job
        self._diagnostics.trace("generate_scene_image.prompt", turn_count=len(job.turns))
        written = self._prompt_writer.write(
            _call(
                request.generation,
                SceneImagePromptRequest(
                    system_prompts=request.instructions,
                    turns=job.turns,
                    language=job.configuration.language,
                    world=job.world,
                ),
            )
        )
        if isinstance(written, Failure):
            return _failure(
                f"Der Bildprompt konnte nicht geschrieben werden: {written.error.message}"
            )
        return Success(written.data.text)


class CompactImagePrompt:
    """Leaf: one model call that shortens a detailed prompt for a compact model."""

    def __init__(self, compactor: CompactImagePromptPort, max_words: int) -> None:
        self._compactor = compactor
        self._max_words = max_words

    def apply(
        self, request: CompactDetailedPromptRequest
    ) -> OperationResult[str, SceneImageError]:
        compacted = self._compactor.compact(
            _call(
                request.generation,
                CompactImagePromptRequest(
                    system_prompts=request.instructions,
                    prompt=request.prompt,
                    max_words=self._max_words,
                ),
            )
        )
        if isinstance(compacted, Failure):
            return _failure(
                f"Der Kurzprompt konnte nicht geschrieben werden: {compacted.error.message}"
            )
        return Success(" ".join(compacted.data.text.split()[: self._max_words]))


class ComposeImagePrompt:
    """Composite Level 1: resolve configuration, then delegate to the prompt leaves.

    The prompt style of the record picks the writer's task. Tag prompts are cut
    to the word limit and double as the refine prompt (no second model call);
    sentence prompts get a compact prompt only when refining. All configuration
    is resolved before the first model call, so a missing prompt task fails
    without spending a call. Trigger words are added to the main prompt last.
    """

    def __init__(
        self,
        prompt_resolver: SceneImagePromptResolver,
        compact_resolver: CompactImagePromptResolver,
        genre_style_resolver: SceneImageGenreStyleResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        write_prompt: WriteDetailedImagePrompt,
        compact_prompt: CompactImagePrompt,
        max_words: int,
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._compact_resolver = compact_resolver
        self._genre_style_resolver = genre_style_resolver
        self._configuration_resolver = generation_configuration_resolver
        self._write_prompt = write_prompt
        self._compact_prompt = compact_prompt
        self._max_words = max_words

    def apply(
        self, request: ComposeImagePromptRequest
    ) -> OperationResult[ComposedImagePrompts, SceneImageError]:
        job = request.job
        record = job.record
        style = record.prompt_style
        configuration = job.configuration
        package = (configuration.prompt_package_id, configuration.prompt_package_version)
        needs_compact = record.refine and style is PromptStyle.SENTENCES
        try:
            task = self._prompt_resolver.resolve(*package, style)
            compact_task = self._compact_resolver.resolve(*package) if needs_compact else None
            genre_style = self._genre_style_resolver.resolve(
                *package, configuration.prompt_profile.genre
            )
        except (KeyError, ValueError) as error:
            return Failure(SceneImageError(SceneImageErrorKind.CONFIGURATION, str(error)))
        generation = self._configuration_resolver.resolve(GenerationTask.SCENE_IMAGE)
        if isinstance(generation, Failure):
            return Failure(
                SceneImageError(SceneImageErrorKind.CONFIGURATION, generation.error.message)
            )

        tags = style is PromptStyle.TAGS
        written = self._write_prompt.apply(
            WriteDetailedImagePromptRequest(
                job,
                compose_system_prompts(
                    task, genre_style, max_words=self._max_words if tags else None
                ),
                generation.data,
            )
        )
        if isinstance(written, Failure):
            return written
        detailed = limit_words(written.data, self._max_words) if tags else written.data
        compact: str | None = None
        if tags and record.refine:
            compact = detailed
        elif compact_task is not None:
            result = self._compact_prompt.apply(
                CompactDetailedPromptRequest(
                    detailed,
                    compose_system_prompts(compact_task, genre_style, max_words=self._max_words),
                    generation.data,
                )
            )
            if isinstance(result, Failure):
                return result
            compact = result.data
        trigger_words = tuple(word for lora in record.loras for word in lora.trigger_words)
        if compact is not None:
            compact = apply_trigger_words(compact, style, trigger_words)
        return Success(
            ComposedImagePrompts(apply_trigger_words(detailed, style, trigger_words), compact)
        )


def _call(generation: GenerationConfiguration, request):
    return LLMGenerationCall(
        model_selection=generation.model_selection,
        generation_options=generation.generation_options,
        request=request,
    )


def _failure(message: str) -> Failure[SceneImageError]:
    return Failure(SceneImageError(SceneImageErrorKind.PROMPT_FAILED, message))


__all__ = [
    "CompactDetailedPromptRequest",
    "CompactImagePrompt",
    "ComposeImagePrompt",
    "ComposeImagePromptRequest",
    "ComposedImagePrompts",
    "WriteDetailedImagePrompt",
    "WriteDetailedImagePromptRequest",
]
