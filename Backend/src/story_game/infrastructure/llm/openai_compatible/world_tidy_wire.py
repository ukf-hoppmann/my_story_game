"""Provider-agnostic request/response mapping of the tidying call."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from story_game.application.llm import (
    LLMGenerationCall,
    ObsoleteEntry,
    ObsoleteReason,
    WorldTidyRequest,
    WorldTidyVerdict,
)

from ..json_schema import strict_json_schema
from .models import ChatMessage, ChatRequest, ChatResponse, JsonSchema

_REASONS = {reason.value for reason in ObsoleteReason}


class _WireObsolete(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    handle: str
    reason: Literal["erledigt", "ueberholt", "belanglos"]


class _WireVerdict(BaseModel):
    """An unusable entry costs itself, not the answer."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    obsolete: list[_WireObsolete]

    @field_validator("obsolete", mode="before")
    @classmethod
    def _keep_what_is_usable(cls, value: object) -> object:
        if not isinstance(value, list):
            return []
        return [
            {"handle": item["handle"], "reason": item["reason"]}
            for item in value
            if isinstance(item, dict)
            and isinstance(item.get("handle"), str)
            and item.get("reason") in _REASONS
        ]


_SCHEMA = strict_json_schema(_WireVerdict)


def build_request(call: LLMGenerationCall[WorldTidyRequest]) -> ChatRequest:
    request = call.request
    sections = ["[language]\n" + request.language]
    for name, lines, separator in (
        ("main_quest", (request.main_quest,) if request.main_quest else (), "\n"),
        ("facts", request.facts, "\n"),
        ("items", request.items, "\n"),
        ("summary", request.summaries, "\n\n"),
        ("narration", request.narrations, "\n\n"),
    ):
        if lines:
            sections.append(f"[{name}]\n" + separator.join(lines))
    return ChatRequest(
        model=call.model_selection.model_id,
        messages=(
            ChatMessage(role="system", content="\n\n".join(request.system_prompts)),
            ChatMessage(role="user", content="\n\n".join(sections)),
        ),
        temperature=call.generation_options.temperature,
        max_tokens=call.generation_options.max_output_tokens,
        response_format=JsonSchema(name="world_tidy", strict=True, schema=_SCHEMA),
    )


def parse_response(response: ChatResponse) -> WorldTidyVerdict:
    wire = _WireVerdict.model_validate_json(response.text)
    return WorldTidyVerdict(
        tuple(ObsoleteEntry(item.handle, ObsoleteReason(item.reason))
            for item in wire.obsolete)
    )


__all__ = ["build_request", "parse_response"]
