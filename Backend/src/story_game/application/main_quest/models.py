"""What the main-quest calls of one turn propose; nothing of it is canonical yet."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import MainQuestOutcome
from story_game.domain import StableId


@dataclass(frozen=True, slots=True)
class MainQuestEnd:
    """The narration ends this quest, the model says."""

    goal_id: StableId
    outcome: MainQuestOutcome
    """``completed`` or ``failed``."""
    quote: str | None
    """Without one the approval drops the end."""


@dataclass(frozen=True, slots=True)
class MainQuestCandidate:
    """The untrusted main-quest part of one turn; either part may be missing."""

    end: MainQuestEnd | None = None
    next: ProposedMainQuest | None = None


__all__ = ["MainQuestCandidate", "MainQuestEnd"]
