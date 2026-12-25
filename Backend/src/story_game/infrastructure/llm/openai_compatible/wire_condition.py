"""The condition as both extraction schemas ask for it."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from story_game.application.llm import CandidateCondition, CandidateLifetime

_LIFETIMES = {
    "momentan": CandidateLifetime.MOMENTARY,
    "anhaltend": CandidateLifetime.PERMANENT,
}
"""The wire words are German: the prompt names exactly these."""


class WireCondition(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, description="A short phrase.")
    lifetime: Literal["momentan", "anhaltend"]


def conditions_from_wire(
    items: list[WireCondition],
) -> tuple[CandidateCondition, ...]:
    return tuple(
        CandidateCondition(item.name, _LIFETIMES[item.lifetime]) for item in items
    )


__all__ = ["WireCondition", "conditions_from_wire"]
