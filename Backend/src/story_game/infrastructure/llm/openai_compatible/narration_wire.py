"""Shared structured-output shape for narration-plus-choices calls.

Story generation and story initialization ask the model for exactly the same
thing — prose plus a few short continuation suggestions — so they share one
wire schema instead of maintaining two identical Pydantic models.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


__all__ = [
    "WireNarrationWithOptions",
    "WireOpening",
]
