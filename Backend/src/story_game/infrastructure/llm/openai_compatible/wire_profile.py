"""The profile of a character as both extraction schemas ask for it."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from story_game.application.llm import CandidateProfile
from story_game.application.profile_text import gender_text
from story_game.domain import PROFILE_TEXT_FIELDS, Gender

_GENDERS = {gender_text(gender): gender for gender in Gender}
"""The wire words are German: the prompt names exactly these."""


class WireProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    age: str | None = None
    gender: Literal["männlich", "weiblich", "divers"] | None = None
    appearance: str | None = Field(default=None, description="Body and face, not clothes.")
    background: str | None = Field(default=None, description="Occupation and origin.")
    traits: str | None = Field(default=None, description="Lasting traits, no moods.")
    abilities: str | None = None


PROFILE_FIELD = Field(
    default=None,
    description=(
        "What the narration states about a character, each a short phrase and null "
        "when it does not say. Null for every other kind."
    ),
)


def profile_from_wire(profile: WireProfile | None) -> CandidateProfile | None:
    if profile is None:
        return None
    return CandidateProfile(
        gender=None if profile.gender is None else _GENDERS[profile.gender],
        **{name: getattr(profile, name) or "" for name in PROFILE_TEXT_FIELDS},
    )


__all__ = ["PROFILE_FIELD", "WireProfile", "profile_from_wire"]
