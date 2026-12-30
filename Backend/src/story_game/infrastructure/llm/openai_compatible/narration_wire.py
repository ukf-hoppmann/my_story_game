"""Shared structured-output shape for narration-plus-choices calls.

Story generation and story initialization ask the model for exactly the same
thing — prose plus a few short continuation suggestions — so they share one
wire schema instead of maintaining two identical Pydantic models.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from story_game.application.initialization_models import ProposedStage


class WireNarrationWithOptions(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    narration: str = Field(min_length=1)
    continuation_options: list[str] = Field(
        description=(
            "3-4 short, mutually distinct suggestions for how the player "
            "could continue, phrased as actions the player could take. "
            "Empty if the scene offers no meaningful alternatives, e.g. an ending."
        ),
    )


class WireOpening(WireNarrationWithOptions):
    """The opening also names the story; a missing title only costs the title."""

    suggested_title: str = Field(
        default="",
        description=(
            "A short, memorable title for this story, based only on the opening "
            "narration. No subtitle and no quotation marks."
        ),
    )

    @field_validator("suggested_title", mode="before")
    @classmethod
    def _no_title_is_empty(cls, value: object) -> object:
        return value if isinstance(value, str) else ""


class WireStage(BaseModel):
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


def usable_stage_list(value: object) -> object:
    """Anything that is not a list of objects costs the stages only."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, (dict, WireStage))]


class WireMainQuest(BaseModel):
    """Empty texts are accepted here: they only cost the quest, not the opening."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = ""
    description: str = ""
    stages: list[WireStage] = Field(default_factory=list)

    _stages = field_validator("stages", mode="before")(usable_stage_list)


def proposed_stages(stages: list[WireStage]) -> tuple[ProposedStage, ...]:
    return tuple(ProposedStage(stage.text, stage.target) for stage in stages)


class WireOpeningWithMainQuest(WireOpening):
    """The opening when a main quest is wanted; the narration stays as it is."""

    main_quest: WireMainQuest | None = None


__all__ = [
    "WireMainQuest",
    "WireNarrationWithOptions",
    "WireOpening",
    "WireOpeningWithMainQuest",
    "WireStage",
    "proposed_stages",
    "usable_stage_list",
]
