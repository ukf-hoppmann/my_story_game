"""What the main-quest call of a turn proposes; nothing of it is canonical yet."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.domain import StableId, StorySequence


@dataclass(frozen=True, slots=True)
class Achieved:
    """Something the model says the narration completes."""

    quote: str | None
    """Without one the approval drops it."""
    stage: str
    """The code of the stage, as the model wrote it."""
    name: str
    counted_at: StorySequence | None = None
    """``None``: the turn of the approval."""


@dataclass(frozen=True, slots=True)
class MainQuestCheck:
    """What the narration does to this quest, the model says."""

    goal_id: StableId
    achieved: tuple[Achieved, ...]
    failed: bool
    quote: str | None
    """The sentence that shows the failure; without one the approval drops it."""


@dataclass(frozen=True, slots=True)
class MainQuestCandidate:
    """The untrusted main-quest part of one turn; empty while nothing happens."""

    check: MainQuestCheck | None = None


__all__ = ["Achieved", "MainQuestCandidate", "MainQuestCheck"]
