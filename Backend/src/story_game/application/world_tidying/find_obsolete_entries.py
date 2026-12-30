"""Ask the model which of the offered entries no longer matter (llm-integration §6e)."""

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
    WorldTidyPort,
    WorldTidyPromptResolver,
    WorldTidyRequest,
)
from story_game.application.main_quest.goal_access import open_main_quest
from story_game.application.prompt_origin import trace_prompt_origin
from story_game.application.story_prompt_sections import (
    entity_line,
    fact_line,
    goal_line,
)
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
    story_model_failure,
)
from story_game.application.world_tidying.models import TidyCandidates, TidyProposal
from story_game.domain import (
    Fact,
    GameConfiguration,
    RelationKind,
    StableId,
    Visibility,
    WorldEntity,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class FindObsoleteEntriesRequest:
    world: WorldState
    candidates: TidyCandidates
    summaries: tuple[str, ...]
    narrations: tuple[str, ...]
    configuration: GameConfiguration


class FindObsoleteEntries:
    """One call with the extraction model; no retry, nothing is written.

    Every entry gets a handle of this call only; the answer comes back with
    what the handles stand for.
    """

    def __init__(
        self,
        prompt_resolver: WorldTidyPromptResolver,
        generation_configuration_resolver: GenerationConfigurationResolver,
        finder: WorldTidyPort,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._prompt_resolver = prompt_resolver
        self._generation_configuration_resolver = generation_configuration_resolver
        self._finder = finder
        self._diagnostics = diagnostics

    def apply(
        self, request: FindObsoleteEntriesRequest
    ) -> OperationResult[TidyProposal, StoryTurnError]:
        world = request.world
        facts = {
            f"f{number}": fact
            for number, fact in enumerate(request.candidates.facts, start=1)
        }
        items = {
            f"i{number}": item
            for number, item in enumerate(request.candidates.items, start=1)
        }
        quest = (
            open_main_quest(world) if request.configuration.quests_enabled else None
        )
        labels = {entity.id: entity.label for entity in world.active_entities}
        try:
            task = self._prompt_resolver.task(request.configuration)
            generation = self._generation_configuration_resolver.resolve(
                GenerationTask.EXTRACTION
            )
            if isinstance(generation, Failure):
                return Failure(story_model_failure(generation.error))
            call = LLMGenerationCall(
                model_selection=generation.data.model_selection,
                generation_options=generation.data.generation_options,
                request=WorldTidyRequest(
                    system_prompts=(task.text,),
                    language=request.configuration.language,
                    facts=tuple(
                        f"{handle}: {_fact(fact, world, labels)}"
                        for handle, fact in facts.items()
                    ),
                    items=tuple(
                        f"{handle}: {_item(item, world, labels)}"
                        for handle, item in items.items()
                    ),
                    main_quest="" if quest is None else goal_line(quest, labels),
                    summaries=request.summaries,
                    narrations=request.narrations,
                ),
            )
        except (KeyError, ValueError) as error:
            return Failure(
                StoryTurnError(StoryTurnErrorKind.INVALID_CONFIGURATION, str(error))
            )

        trace_prompt_origin(
            self._diagnostics,
            task="find_obsolete_entries",
            configuration=request.configuration,
            prompt_ids=(task.id,),
            directive_ids=(),
            sections={
                "system": "\n".join(call.request.system_prompts),
                "facts": "\n".join(call.request.facts),
                "items": "\n".join(call.request.items),
                "narration": "".join(call.request.narrations),
            },
        )
        self._diagnostics.trace(
            "find_obsolete_entries.call", facts=len(facts), items=len(items)
        )
        found = self._finder.find(call)
        if isinstance(found, Failure):
            self._diagnostics.record(
                ModelCallFailed(task="world_tidy", error=found.error)
            )
            return Failure(story_model_failure(found.error))
        self._diagnostics.trace(
            "find_obsolete_entries.result",
            content=self._diagnostics.content(
                "find_obsolete_entries.result", obsolete=found.data.obsolete
            ),
            count=len(found.data.obsolete),
        )
        handles = {handle: fact.id for handle, fact in facts.items()}
        handles |= {handle: item.id for handle, item in items.items()}
        return Success(TidyProposal(found.data.obsolete, handles))


def _fact(fact: Fact, world: WorldState, labels: dict[StableId, str]) -> str:
    knowers = tuple(
        labels[entry.actor_id]
        for entry in world.active_knowledge
        if entry.fact_id == fact.id and entry.forgotten_at is None
    )
    line = fact_line(fact, labels, knowers)
    return line if fact.visibility == Visibility.public() else f"{line} [geheim]"


_HOLDERS = {
    RelationKind.POSSESSES: "Besitzer",
    RelationKind.CONTAINS: "liegt in",
}


def _item(item: WorldEntity, world: WorldState, labels: dict[StableId, str]) -> str:
    where = [
        f"Ort: {labels[link.target_id]}"
        for link in world.active_links
        if link.kind is RelationKind.LOCATED_IN and link.source_id == item.id
    ] + [
        f"{_HOLDERS[link.kind]}: {labels[link.source_id]}"
        for link in world.active_links
        if link.kind in _HOLDERS and link.target_id == item.id
    ]
    return " — ".join((entity_line(item), *where))


__all__ = ["FindObsoleteEntries", "FindObsoleteEntriesRequest"]
