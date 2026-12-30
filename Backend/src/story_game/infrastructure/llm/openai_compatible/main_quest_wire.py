"""Provider-agnostic request/response mapping for the two main-quest calls."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from story_game.application.initialization_models import (
    ProposedMainQuest,
    ProposedStage,
)
from story_game.application.llm import (
    LLMGenerationCall,
    MainQuestAchievement,
    MainQuestCheckRequest,
    MainQuestDerivationRequest,
    MainQuestOutcome,
    MainQuestVerdict,
)

from story_game.application.story_prompt_sections import stage_status

from ..json_schema import strict_json_schema
from .models import ChatMessage, ChatRequest, ChatResponse, JsonSchema


_ACHIEVED_FIELDS = ("quote", "stage", "name")


class _WireStage(BaseModel):
    """One stage as answered; the Application decides what is usable."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = ""
    target: int = 1

    @field_validator("text", mode="before")
    @classmethod
    def _no_text_is_empty(cls, value: object) -> object:
        return value if isinstance(value, str) else ""

    @field_validator("target", mode="before")
    @classmethod
    def _no_number_is_one(cls, value: object) -> object:
        return value if isinstance(value, int) else 1


def _usable_stage_list(value: object) -> object:
    """Anything that is not a list of objects costs the stages only."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, (dict, _WireStage))]


def _proposed_stages(stages: list[_WireStage]) -> tuple[ProposedStage, ...]:
    return tuple(ProposedStage(stage.text, stage.target) for stage in stages)


class _WireAchieved(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    quote: str = ""
    stage: str = ""
    name: str = ""


class _WireVerdict(BaseModel):
    """Unusable parts cost an entry, not the answer (llm-integration §6d)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    achieved: list[_WireAchieved] = Field(default_factory=list)
    outcome: Literal["open", "failed"]
    quote: str

    @field_validator("achieved", mode="before")
    @classmethod
    def _keep_what_is_usable(cls, value: object) -> object:
        if not isinstance(value, list):
            return []
        return [
            {
                key: item[key] if isinstance(item.get(key), str) else ""
                for key in _ACHIEVED_FIELDS
            }
            for item in value
            if isinstance(item, dict)
        ]

    @field_validator("outcome", mode="before")
    @classmethod
    def _completed_is_counted_not_reported(cls, value: object) -> object:
        return "open" if value == "completed" else value


class _WireQuest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    stages: list[_WireStage] = Field(default_factory=list)

    _stages = field_validator("stages", mode="before")(_usable_stage_list)


_CHECK_SCHEMA = strict_json_schema(_WireVerdict)
_NEXT_SCHEMA = strict_json_schema(_WireQuest)


def build_check_request(
    call: LLMGenerationCall[MainQuestCheckRequest],
) -> ChatRequest:
    request = call.request
    quest = [f"title: {request.title}", f"description: {request.description}"]
    if request.owners:
        quest.append("owners: " + ", ".join(request.owners))
    quest.append("stages:")
    quest += [
        f"- s{number}: {stage.text} ({stage_status(stage.target, stage.counted)})"
        for number, stage in enumerate(request.stages, start=1)
    ]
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
    return MainQuestVerdict(
        MainQuestOutcome(wire.outcome),
        wire.quote,
        tuple(
            MainQuestAchievement(item.quote, item.stage, item.name)
            for item in wire.achieved
        ),
    )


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
        wire.title, wire.description, _proposed_stages(wire.stages)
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
