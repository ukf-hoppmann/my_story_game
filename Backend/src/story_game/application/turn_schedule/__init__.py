"""Global admin setting: which model calls of a turn run at the same time.

It covers the calls after the narration, i.e. the parts of the turn extraction
and the summary. How many parts the extraction has is ``[extraction] parts``.
"""

from .errors import TurnScheduleError, TurnScheduleErrorKind
from .models import (
    DEFAULT_TURN_SCHEDULE,
    MAX_PARALLEL_CALLS,
    MIN_PARALLEL_CALLS,
    TurnScheduleSetting,
)
from .operations import (
    GetTurnSchedule,
    GetTurnScheduleRequest,
    SetTurnSchedule,
    SetTurnScheduleRequest,
    StoredTurnSchedulePolicy,
    TurnScheduleOperations,
)
from .ports import (
    TurnSchedulePolicy,
    TurnScheduleSettingReader,
    TurnScheduleSettingWriter,
    TurnScheduleStoreError,
)

__all__ = [
    "DEFAULT_TURN_SCHEDULE",
    "GetTurnSchedule",
    "GetTurnScheduleRequest",
    "MAX_PARALLEL_CALLS",
    "MIN_PARALLEL_CALLS",
    "SetTurnSchedule",
    "SetTurnScheduleRequest",
    "StoredTurnSchedulePolicy",
    "TurnScheduleError",
    "TurnScheduleErrorKind",
    "TurnScheduleOperations",
    "TurnSchedulePolicy",
    "TurnScheduleSetting",
    "TurnScheduleSettingReader",
    "TurnScheduleSettingWriter",
    "TurnScheduleStoreError",
]
