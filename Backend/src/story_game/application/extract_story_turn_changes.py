"""Ask the model which changes one turn's prose implies for the world."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    ModelCallFailed,
    NullDiagnosticsLog,
    present,
)
from story_game.application.extraction_trace import (
    trace_evidence,
    trace_narration_mentions,
    trace_projection,
)
from story_game.application.llm import (
    ExtractionPart,
    ExtractionPromptSelection,
    ExtractionPromptSelectionResolver,
    GenerationConfiguration,
    GenerationConfigurationResolver,
    GenerationTask,
    LLMError,
    LLMGenerationCall,
    TurnChangeCandidate,
    TurnExtractionPort,
    TurnExtractionRequest,
)
from story_game.application.merge_extraction_parts import (
    MergeExtractionParts,
    MergeExtractionPartsRequest,
    PartCandidate,
)
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerpt,
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import (
    TurnExtractionProjection,
    extraction_projection,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
    story_model_failure,
)
from story_game.application.turn_call_pool import TurnCallPool
from story_game.domain import GameConfiguration, StableId, WorldState


_ENTITIES = ExtractionPart.ENTITIES
_RELATIONS = ExtractionPart.RELATIONS
_FACTS = ExtractionPart.FACTS

PART_GROUPS: dict[int, tuple[tuple[ExtractionPart, ...], ...]] = {
    1: ((_ENTITIES, _RELATIONS, _FACTS),),
    2: ((_ENTITIES, _RELATIONS), (_FACTS,)),
    3: ((_ENTITIES,), (_RELATIONS,), (_FACTS,)),
}
"""Number of calls -> the parts each call answers."""

_SECTIONS = {
    _ENTITIES: ("scene", "register", "entities"),
    _RELATIONS: ("scene", "register", "relations"),
    _FACTS: ("register", "facts"),
}


@dataclass(frozen=True, slots=True)
class ExtractStoryTurnChangesRequest:
    world: WorldState
    """The world the narration is compared with, before this turn's changes."""
    controlled_entity_ids: tuple[StableId, ...]
    configuration: GameConfiguration
    narration: str
    with_evidence: bool = True
    base_revision: int | None = None
    """Revision of the world the turn was based on; only for the analysis line."""
    pool: TurnCallPool | None = None
    """Shared limit for the calls of the turn; without it all parts run at once."""
    opening: bool = False
    """The narration is the opening of a new game; every call is told so."""

    def __post_init__(self) -> None:
        narration = self.narration.strip()
        if not narration:
            raise ValueError("Die Erzählung darf nicht leer sein")
        object.__setattr__(self, "narration", narration)


@dataclass(frozen=True, slots=True)
class ExtractedTurnChanges:
    """The untrusted proposal together with the handles it was phrased in.

    The projection travels with the candidate because only it can turn the
    handles back into stable IDs, and it must be the very same one the model
    saw.
    """

    candidate: TurnChangeCandidate
    projection: TurnExtractionProjection


def build_extract_story_turn_changes(
    prompt_resolver: ExtractionPromptSelectionResolver,
    generation_configuration_resolver: GenerationConfigurationResolver,
    extractor: TurnExtractionPort,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    *,
    parts: int = 1,
    select_excerpt: SelectExtractionExcerpt = build_extraction_excerpt_selection(),
    merge_parts: MergeExtractionParts = MergeExtractionParts(),
) -> ExtractStoryTurnChanges:
    """Wire the extraction with the default excerpt selection and merge."""
    return ExtractStoryTurnChanges(
        prompt_resolver,
        generation_configuration_resolver,
        extractor,
        diagnostics,
        parts=parts,
        select_excerpt=select_excerpt,
        merge_parts=merge_parts,
    )


class ExtractStoryTurnChanges:
    """Compare new prose against the current world and collect a proposal.

    The player's input stays out of this call on purpose: what actually
    happened is what the narration says, not what the player attempted.
    """

    def __init__(
        self,
        prompt_resolver: ExtractionPromptSelectionResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        extractor: TurnExtractionPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        parts: int = 1,
        select_excerpt: SelectExtractionExcerpt,
        merge_parts: MergeExtractionParts,
    ) -> None:
        if parts not in PART_GROUPS:
            raise ValueError("parts muss 1, 2 oder 3 sein")
        self._groups = PART_GROUPS[parts]
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._extractor = extractor
        self._diagnostics = diagnostics
        self._select_excerpt = select_excerpt
        self._merge_parts = merge_parts

    def apply(
        self, request: ExtractStoryTurnChangesRequest
    ) -> OperationResult[ExtractedTurnChanges, StoryTurnError | ContextSelectionError]:
        excerpt = self._select_excerpt.apply(
            SelectExtractionExcerptRequest(
                request.world, request.controlled_entity_ids, request.narration
            )
        )
        if isinstance(excerpt, Failure):
            return excerpt
        projection = extraction_projection(excerpt.data)
        trace_projection(self._diagnostics, projection)
        trace_narration_mentions(self._diagnostics, projection, request.narration)
        self._diagnostics.trace(
            "extract_story_turn_changes.request",
            content=self._diagnostics.content(
                "extract_story_turn_changes.request",
                narration=request.narration,
                world_state=projection.text,
            ),
            narration_chars=len(request.narration),
            projection_chars=len(projection.text),
            **present(base_revision=request.base_revision),
        )
        try:
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.EXTRACTION
            )
            if isinstance(generation, Failure):
                return Failure(story_model_failure(generation.error))
            calls = [
                self._prepare(request, projection, group, generation.data)
                for group in self._groups
            ]
        except (KeyError, ValueError) as error:
            return Failure(
                StoryTurnError(StoryTurnErrorKind.INVALID_CONFIGURATION, str(error))
            )

        results = self._run(calls, request.pool)
        candidates: list[PartCandidate] = []
        for group, result in zip(self._groups, results):
            if isinstance(result, Failure):
                return Failure(story_model_failure(result.error))
            candidates.append(PartCandidate(group, result.data))
        if len(candidates) == 1:
            candidate = candidates[0].candidate
        else:
            candidate = self._merge_parts.apply(
                MergeExtractionPartsRequest(
                    tuple(candidates), frozenset(projection.entity_handles)
                )
            ).data
        trace_evidence(self._diagnostics, candidate, request.narration)
        self._diagnostics.trace(
            "extract_story_turn_changes.result",
            content=self._diagnostics.content(
                "extract_story_turn_changes.result", candidate=candidate
            ),
        )
        return Success(ExtractedTurnChanges(candidate, projection))

    def _prepare(
        self,
        request: ExtractStoryTurnChangesRequest,
        projection: TurnExtractionProjection,
        group: tuple[ExtractionPart, ...],
        generation: GenerationConfiguration,
    ) -> LLMGenerationCall[TurnExtractionRequest]:
        """One call with the prompts and the world sections of its parts."""
        package = (
            request.configuration.prompt_package_id,
            request.configuration.prompt_package_version,
        )
        selections: tuple[ExtractionPromptSelection, ...]
        if len(self._groups) == 1:
            selections = (self._prompt_resolver.resolve(*package),)
            world_state = projection.text
        else:
            selections = tuple(
                self._prompt_resolver.resolve_part(*package, part) for part in group
            )
            world_state = projection.text_for(
                {name for part in group for name in _SECTIONS[part]}
            )
        directives = {d.id: d for s in selections for d in s.directives}
        tasks = [selection.task for selection in selections]
        if request.opening:
            tasks.append(self._prompt_resolver.opening(*package))
        call = LLMGenerationCall(
            model_selection=generation.model_selection,
            generation_options=generation.generation_options,
            request=TurnExtractionRequest(
                system_prompts=(
                    *(task.text for task in tasks),
                    selections[0].option.description,
                    *(directive.text for directive in directives.values()),
                ),
                narration=request.narration,
                world_state=world_state,
                language=request.configuration.language,
                with_evidence=request.with_evidence,
                parts=group,
            ),
        )
        trace_prompt_origin(
            self._diagnostics,
            task="extract_story_turn_changes",
            configuration=request.configuration,
            prompt_ids=(*(task.id for task in tasks), selections[0].option.option_id),
            directive_ids=tuple(directives),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "world": call.request.world_state,
                "narration": call.request.narration,
            },
            flags={"with_evidence": request.with_evidence},
        )
        return call

    def _run(
        self,
        calls: list[LLMGenerationCall[TurnExtractionRequest]],
        pool: TurnCallPool | None,
    ) -> list[OperationResult[TurnChangeCandidate, LLMError]]:
        """Run the calls as the pool allows and wait for all of them."""
        if pool is None:
            with TurnCallPool(len(calls)) as own:
                return self._run(calls, own)
        if len(calls) == 1:
            return pool.run_all([partial(self._call, calls[0], "extraction", 1)])
        return pool.run_all(
            [
                partial(
                    self._call,
                    call,
                    "extraction_" + "_".join(part.value for part in call.request.parts),
                    2,
                )
                for call in calls
            ]
        )

    def _call(
        self,
        call: LLMGenerationCall[TurnExtractionRequest],
        task: str,
        attempts: int,
    ) -> OperationResult[TurnChangeCandidate, LLMError]:
        """One call; a part of a split extraction is tried a second time."""
        for _ in range(attempts):
            extracted = self._extractor.extract(call)
            if not isinstance(extracted, Failure):
                break
            self._diagnostics.record(ModelCallFailed(task=task, error=extracted.error))
        return extracted
