"""The profile of a character as both extraction schemas ask for it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from story_game.application.llm import CandidateProfile
from story_game.domain import PROFILE_FIELDS


class WireProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    age: str | None = None
    gender: str | None = None
    appearance: str | None = Field(default=None, description="Body and face, not clothes.")
    background: str | None = Field(default=None, description="Role and origin.")
    traits: str | None = None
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
        **{name: getattr(profile, name) or "" for name in PROFILE_FIELDS}
    )


__all__ = ["PROFILE_FIELD", "WireProfile", "profile_from_wire"]
