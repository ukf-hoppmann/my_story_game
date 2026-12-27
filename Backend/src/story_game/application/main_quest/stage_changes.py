"""Pure changes of the stages of a goal that no model call is part of."""

from __future__ import annotations

from dataclasses import replace

from story_game.domain import GoalStage


def without_last_counted(stages: tuple[GoalStage, ...]) -> tuple[GoalStage, ...]:
    """Without the entry counted last: the latest turn, then the last stage."""
    last = max(
        (
            (entry.counted_at.value, stage_index, entry_index)
            for stage_index, stage in enumerate(stages)
            for entry_index, entry in enumerate(stage.entries)
        ),
        default=None,
    )
    if last is None:
        return stages
    return without_entry(stages, last[1], last[2])


def without_entry(
    stages: tuple[GoalStage, ...], stage_index: int, entry_index: int
) -> tuple[GoalStage, ...]:
    """Without one entry; both positions must exist."""
    stage = stages[stage_index]
    entries = stage.entries[:entry_index] + stage.entries[entry_index + 1 :]
    changed = replace(stage, entries=entries)
    return (*stages[:stage_index], changed, *stages[stage_index + 1 :])


__all__ = ["without_entry", "without_last_counted"]
