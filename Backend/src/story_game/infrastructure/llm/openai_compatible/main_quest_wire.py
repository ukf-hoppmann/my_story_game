"""Provider-agnostic request/response mapping for the two main-quest calls."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import (
    LLMGenerationCall,
    MainQuestCheckRequest,
    MainQuestDerivationRequest,
    MainQuestOutcome,
    MainQuestVerdict,
)

from ..json_schema import strict_json_schema
from .models import ChatMessage, ChatRequest, ChatResponse, JsonSchema
from .narration_wire import WireStage, proposed_stages, usable_stage_list


class _WireVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    outcome: Literal["open", "completed", "failed"]
    quote: str


class _WireQuest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    stages: list[WireStage] = Field(default_factory=list)

    _stages = field_validator("stages", mode="before")(usable_stage_list)


_CHECK_SCHEMA = strict_json_schema(_WireVerdict)
_NEXT_SCHEMA = strict_json_schema(_WireQuest)


def build_check_request(
    call: LLMGenerationCall[MainQuestCheckRequest],
) -> ChatRequest:
    request = call.request
    quest = [f"title: {request.title}", f"description: {request.description}"]
    if request.owners:
        quest.append("owners: " + ", ".join(request.owners))
    sections = (
        "[language]\n" + request.language,
        "[main_quest]\n" + "\n".join(quest),
        "[narration]\n" + "\n\n".join(request.narrations),
    )
    return _chat_request(
        call, request.system_prompts, sections, "main_quest_check", _CHECK_SCHEMA
    )


def parse_check_response(response: ChatResponse) -> MainQuestVerdict:
    wire = _WireVerdict.model_validate_json(response.text)
    return MainQuestVerdict(MainQuestOutcome(wire.outcome), wire.quote)


def build_derivation_request(
    call: LLMGenerationCall[MainQuestDerivationRequest],
) -> ChatRequest:
    request = call.request
    sections = ["[configuration]\n" + request.configuration]
    if request.initial_prompt:
        sections.append("[initial_prompt]\n" + request.initial_prompt)
    sections += [
        # Already carries its own [summary] and [recent_turns] headings.
        request.story_state,
        "[narration]\n" + request.narration,
    ]
    for name, lines in (
        ("player_characters", request.player_characters),
        ("ended_quests", request.ended_quests),
    ):
        if lines:
            sections.append(f"[{name}]\n" + "\n".join(lines))
    return _chat_request(
        call, request.system_prompts, sections, "main_quest_next", _NEXT_SCHEMA
    )


def parse_derivation_response(response: ChatResponse) -> ProposedMainQuest:
    wire = _WireQuest.model_validate_json(response.text)
    return ProposedMainQuest(
        wire.title, wire.description, proposed_stages(wire.stages)
    )


def _chat_request(call, system_prompts, sections, name, schema) -> ChatRequest:
    return ChatRequest(
        model=call.model_selection.model_id,
        messages=(
            ChatMessage(role="system", content="\n\n".join(system_prompts)),
            ChatMessage(role="user", content="\n\n".join(sections)),
        ),
        temperature=call.generation_options.temperature,
        max_tokens=call.generation_options.max_output_tokens,
        response_format=JsonSchema(name=name, strict=True, schema=schema),
    )


__all__ = [
    "build_check_request",
    "build_derivation_request",
    "parse_check_response",
    "parse_derivation_response",
]
