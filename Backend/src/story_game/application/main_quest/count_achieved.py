"""Count what a check names and decide whether the quest ends.

Pure, and the only place for this: the turn asks before the approval to derive
the next quest, the approval asks again to write the goal (``story-turn`` rule
4, "Goals").
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from story_game.application.extraction_trace import normalize_name
from story_game.application.main_quest.models import Achieved, MainQuestCheck
from story_game.domain import (
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    InvariantCode,
    StorySequence,
    all_stages_full,
)


@dataclass(frozen=True, slots=True)
class Counted:
    """One accepted achievement."""

    index: int
    """Position among the achievements of the check."""
    stage: int
    entry: GoalStageEntry
    quote: str


@dataclass(frozen=True, slots=True)
class Judgement:
    stages: tuple[GoalStage, ...]
    """With the accepted entries."""
    counted: tuple[Counted, ...]
    rejected: tuple[tuple[int, InvariantCode], ...]
    status: GoalStatus | None
    """``completed`` or ``failed``; ``None``: the quest stays open."""
    end_code: InvariantCode | None
    """Why a reported failure is dropped."""


def judge_check(
    stages: tuple[GoalStage, ...],
    check: MainQuestCheck,
    turn: StorySequence,
    one_per_stage: bool,
) -> Judgement:
    """``one_per_stage`` holds in a turn; a recheck may count several."""
    counted: list[Counted] = []
    rejected: list[tuple[int, InvariantCode]] = []
    taken: set[int] = set()
    for index, item in enumerate(check.achieved):
        stage_index = _stage_index(item.stage, len(stages))
        code = _refusal(stages, stage_index, item)
        if code is None and one_per_stage and stage_index in taken:
            code = InvariantCode.GOAL_ENTRY_DUPLICATE
        if code is not None:
            rejected.append((index, code))
            continue
        assert stage_index is not None and item.quote is not None
        entry = GoalStageEntry(item.name, item.counted_at or turn)
        stage = stages[stage_index]
        stages = (
            *stages[:stage_index],
            replace(stage, entries=(*stage.entries, entry)),
            *stages[stage_index + 1 :],
        )
        taken.add(stage_index)
        counted.append(Counted(index, stage_index, entry, item.quote))

    status: GoalStatus | None = None
    end_code: InvariantCode | None = None
    if all_stages_full(stages):
        status = GoalStatus.COMPLETED
        if check.failed:
            end_code = InvariantCode.GOAL_COMPLETION_INVALID
    elif check.failed:
        if check.quote is None:
            end_code = InvariantCode.GOAL_END_WITHOUT_QUOTE
        else:
            status = GoalStatus.FAILED
    return Judgement(stages, tuple(counted), tuple(rejected), status, end_code)


def _stage_index(code: str, count: int) -> int | None:
    """``s1`` is the first stage.

    Compared with the codes that exist, never read as a number: whatever the
    model writes only costs the entry.
    """
    codes = [f"s{number}" for number in range(1, count + 1)]
    code = code.strip().casefold()
    return codes.index(code) if code in codes else None


def _refusal(
    stages: tuple[GoalStage, ...], stage_index: int | None, item: Achieved
) -> InvariantCode | None:
    if stage_index is None:
        return InvariantCode.GOAL_STAGE_UNKNOWN
    stage = stages[stage_index]
    if stage.full:
        return InvariantCode.GOAL_STAGE_FULL
    if item.quote is None:
        return InvariantCode.GOAL_ENTRY_WITHOUT_QUOTE
    name = normalize_name(item.name)
    if not name:
        return InvariantCode.GOAL_STAGES_INVALID
    if any(normalize_name(entry.name) == name for entry in stage.entries):
        return InvariantCode.GOAL_ENTRY_DUPLICATE
    return None


__all__ = ["Counted", "Judgement", "judge_check"]
