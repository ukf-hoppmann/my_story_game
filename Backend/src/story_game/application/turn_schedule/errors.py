"""Expected failures of the turn-schedule setting."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TurnScheduleErrorKind(StrEnum):
    INVALID_MAX_PARALLEL_CALLS = "invalid_max_parallel_calls"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class TurnScheduleError:
    kind: TurnScheduleErrorKind
    message: str


__all__ = ["TurnScheduleError", "TurnScheduleErrorKind"]
