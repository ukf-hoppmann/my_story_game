"""Whether a summary is due, and which turns it covers."""

from __future__ import annotations

from story_game.application.llm import SummarizedTurn
from story_game.domain import StorySequence, StoryState

from .models import MAX_WINDOW_TURNS, SummaryWindow


def plan_summary_window(
    story: StoryState, new_turn: SummarizedTurn, interval: int
) -> SummaryWindow | None:
    """The window for the segment that goes with ``new_turn``, or ``None``.

    ``story`` holds the turns before ``new_turn``. A segment is due once at
    least ``interval`` turns, the new one included, follow the last segment.
    The window starts right after that segment, so the chain has no gaps even
    after a failed summary or a changed interval. It holds at most
    ``MAX_WINDOW_TURNS`` of the oldest open turns; the rest stays open.
    """
    new_sequence = story.current_turn_sequence + 1
    covered = story.summaries[-1].through_sequence.value if story.summaries else 0
    if new_sequence - covered < interval:
        return None
    through = min(new_sequence, covered + MAX_WINDOW_TURNS)
    turns = tuple(
        SummarizedTurn(turn.player_input, turn.narration)
        for turn in story.turns[covered:through]
    )
    if through == new_sequence:
        turns += (new_turn,)
    return SummaryWindow(StorySequence(covered + 1), StorySequence(through), turns)


__all__ = ["plan_summary_window"]
