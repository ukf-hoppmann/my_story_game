"""Transport shapes for the admin endpoints over the prompt sets."""

from __future__ import annotations

from pydantic import Field

from .common import APIModel


class PromptSetModel(APIModel):
    label: str = Field(min_length=1)
    is_active: bool
    missing_options: list[str]
    """Option keys of the default set this set lacks; any makes it unselectable."""


class PromptSetsOverviewModel(APIModel):
    active: str = Field(min_length=1)
    sets: list[PromptSetModel]


class SelectPromptSetRequestModel(APIModel):
    label: str = Field(min_length=1)
