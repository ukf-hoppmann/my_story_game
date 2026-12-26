"""Read and change the global turn schedule, and the policy built on it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    TurnScheduleSettingUnavailable,
)

from .errors import TurnScheduleError, TurnScheduleErrorKind
from .models import (
    DEFAULT_TURN_SCHEDULE,
    MAX_PARALLEL_CALLS,
    MIN_PARALLEL_CALLS,
    TurnScheduleSetting,
)
from .ports import (
    TurnScheduleSettingReader,
    TurnScheduleSettingWriter,
    TurnScheduleStoreError,
)


def _store_unavailable() -> Failure[TurnScheduleError]:
    return Failure(
        TurnScheduleError(
            TurnScheduleErrorKind.STORE_UNAVAILABLE,
            "Die Einstellung zum Ablauf eines Zugs konnte nicht gelesen oder"
            " gespeichert werden.",
        )
    )


@dataclass(frozen=True, slots=True)
class GetTurnScheduleRequest:
    pass


class GetTurnSchedule:
    """The setting in force; the default when none was ever stored."""

    def __init__(self, reader: TurnScheduleSettingReader) -> None:
        self._reader = reader

    def apply(
        self, request: GetTurnScheduleRequest
    ) -> OperationResult[TurnScheduleSetting, TurnScheduleError]:
        try:
            stored = self._reader.load()
        except TurnScheduleStoreError:
            return _store_unavailable()
        return Success(stored or DEFAULT_TURN_SCHEDULE)


@dataclass(frozen=True, slots=True)
class SetTurnScheduleRequest:
    max_parallel_calls: int
    summary_alongside_extraction: bool
    edited_by: str


class SetTurnSchedule:
    """Check the number of calls, then store the setting for all games."""

    def __init__(
        self,
        writer: TurnScheduleSettingWriter,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._writer = writer
        self._now = now

    def apply(
        self, request: SetTurnScheduleRequest
    ) -> OperationResult[TurnScheduleSetting, TurnScheduleError]:
        if not MIN_PARALLEL_CALLS <= request.max_parallel_calls <= MAX_PARALLEL_CALLS:
            return Failure(
                TurnScheduleError(
                    TurnScheduleErrorKind.INVALID_MAX_PARALLEL_CALLS,
                    "Die Anzahl gleichzeitiger Modellaufrufe muss zwischen"
                    f" {MIN_PARALLEL_CALLS} und {MAX_PARALLEL_CALLS} liegen.",
                )
            )
        setting = TurnScheduleSetting(
            request.max_parallel_calls,
            request.summary_alongside_extraction,
            self._now(),
            request.edited_by,
        )
        try:
            return Success(self._writer.save(setting))
        except TurnScheduleStoreError:
            return _store_unavailable()


@dataclass(frozen=True, slots=True)
class TurnScheduleOperations:
    get: GetTurnSchedule
    set: SetTurnSchedule


class StoredTurnSchedulePolicy:
    """Reads the stored setting anew for every turn.

    If it cannot be read, the turn runs with the default: the schedule only
    affects how long a turn takes, never what it stores.
    """

    def __init__(
        self,
        reader: TurnScheduleSettingReader,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._reader = reader
        self._diagnostics = diagnostics

    def schedule(self) -> TurnScheduleSetting:
        try:
            stored = self._reader.load()
        except TurnScheduleStoreError:
            self._diagnostics.record(TurnScheduleSettingUnavailable())
            return DEFAULT_TURN_SCHEDULE
        return stored or DEFAULT_TURN_SCHEDULE


__all__ = [
    "GetTurnSchedule",
    "GetTurnScheduleRequest",
    "SetTurnSchedule",
    "SetTurnScheduleRequest",
    "StoredTurnSchedulePolicy",
    "TurnScheduleOperations",
]
