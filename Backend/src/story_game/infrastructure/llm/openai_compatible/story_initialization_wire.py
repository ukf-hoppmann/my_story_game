"""Provider-agnostic request/response mapping for the opening-prose call."""

from __future__ import annotations

from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    ProposedMainQuest,
)
from story_game.application.llm import (
    InitialStoryText,
    LLMGenerationCall,
    StoryInitializationRequest,
)
from story_game.application.profile_text import profile_text

from ..json_schema import strict_json_schema
from .models import ChatMessage, ChatRequest, ChatResponse, JsonSchema
from .narration_wire import (
    WireMainQuest,
    WireOpening,
    WireOpeningWithMainQuest,
    proposed_stages,
)

_SCHEMA = strict_json_schema(WireOpening)
_QUEST_SCHEMA = strict_json_schema(WireOpeningWithMainQuest)


def build_request(call: LLMGenerationCall[StoryInitializationRequest]) -> ChatRequest:
    return ChatRequest(
        model=call.model_selection.model_id,
        messages=_messages_for(call.request),
        temperature=call.generation_options.temperature,
        max_tokens=call.generation_options.max_output_tokens,
        response_format=JsonSchema(
            name="story_initialization",
            strict=True,
            schema=_QUEST_SCHEMA if call.request.main_quest_wanted else _SCHEMA,
        ),
    )


def parse_response(
    response: ChatResponse, *, main_quest_wanted: bool = False
) -> InitialStoryText:
    if not main_quest_wanted:
        wire = WireOpening.model_validate_json(response.text)
        return InitialStoryText(
            wire.narration,
            tuple(wire.continuation_options),
            suggested_title=wire.suggested_title,
        )
    with_quest = WireOpeningWithMainQuest.model_validate_json(response.text)
    return InitialStoryText(
        with_quest.narration,
        tuple(with_quest.continuation_options),
        _main_quest(with_quest.main_quest),
        with_quest.suggested_title,
    )


def _main_quest(wire: WireMainQuest | None) -> ProposedMainQuest | None:
    if wire is None or not wire.title or not wire.description:
        return None
    return ProposedMainQuest(
        wire.title, wire.description, proposed_stages(wire.stages)
    )


def _messages_for(request: StoryInitializationRequest) -> tuple[ChatMessage, ...]:
    sections = [
        "[configuration]\n" + request.configuration,
        "[initial_prompt]\n" + request.initial_prompt,
    ]
    if request.controllable_characters:
        lines = [_character_lines(item) for item in request.controllable_characters]
        sections.append("[controllable_characters]\n" + "\n".join(lines))
    return (
        ChatMessage(role="system", content="\n\n".join(request.system_prompts)),
        ChatMessage(role="user", content="\n\n".join(sections)),
    )


def _character_lines(character: ControllableCharacterSeed) -> str:
    lines = [
        f"- Name: {character.name}",
        f"  Beschreibung: {character.description or 'Keine zusätzliche Beschreibung.'}",
    ]
    if profile := profile_text(character.profile):
        lines.append(f"  {profile}")
    return "\n".join(lines)


__all__ = ["build_request", "parse_response"]
