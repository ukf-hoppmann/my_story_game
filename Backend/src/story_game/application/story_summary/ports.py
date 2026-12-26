"""Narrow ports owned by the story-summary policy and its setting."""

from __future__ import annotations

from typing import Protocol

from story_game.application.llm import SummarizedTurn
from story_game.domain import StoryState

from .models import StorySummarySetting, SummaryWindow


class StorySummaryStoreError(Exception):
    """The stored summary setting cannot be read or written."""


class StorySummarySettingReader(Protocol):
    def load(self) -> StorySummarySetting | None:
        """The stored setting, or ``None`` when none was ever saved."""
        ...


class StorySummarySettingWriter(Protocol):
    def save(self, setting: StorySummarySetting) -> StorySummarySetting: ...


class SummaryPolicy(Protocol):
    """Decides whether a turn adds a summary segment (root architecture rule 4)."""

    def window(
        self, story: StoryState, new_turn: SummarizedTurn
    ) -> SummaryWindow | None:
        """The turns to condense, or ``None`` when no summary is due."""
        ...


__all__ = [
    "StorySummarySettingReader",
    "StorySummarySettingWriter",
    "StorySummaryStoreError",
    "SummaryPolicy",
]
