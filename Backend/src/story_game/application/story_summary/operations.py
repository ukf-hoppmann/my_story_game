"""Read and change the global summary interval, and the policy built on it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import (
    DiagnosticsLog,
    NullDiagnosticsLog,
    StorySummarySettingUnavailable,
)
from story_game.application.llm import SummarizedTurn
from story_game.domain import StoryState

from .errors import StorySummaryError, StorySummaryErrorKind
from .models import (
    MAX_INTERVAL,
    MIN_INTERVAL,
    StorySummarySetting,
    SummaryWindow,
)
from .policy import plan_summary_window
from .ports import (
    StorySummarySettingReader,
    StorySummarySettingWriter,
    StorySummaryStoreError,
)


def _store_unavailable() -> Failure[StorySummaryError]:
    return Failure(
        StorySummaryError(
            StorySummaryErrorKind.STORE_UNAVAILABLE,
            "Die Einstellung zur Zusammenfassung konnte nicht gelesen oder"
            " gespeichert werden.",
        )
    )


@dataclass(frozen=True, slots=True)
class GetStorySummarySettingRequest:
    pass


class GetStorySummarySetting:
    """The setting in force; the configured default when none was ever stored."""

    def __init__(self, reader: StorySummarySettingReader, default_interval: int) -> None:
        self._reader = reader
        self._default_interval = default_interval

    def apply(
        self, request: GetStorySummarySettingRequest
    ) -> OperationResult[StorySummarySetting, StorySummaryError]:
        try:
            stored = self._reader.load()
        except StorySummaryStoreError:
            return _store_unavailable()
        return Success(stored or StorySummarySetting(self._default_interval))


@dataclass(frozen=True, slots=True)
class SetStorySummarySettingRequest:
    interval: int
    edited_by: str


class SetStorySummarySetting:
    """Check the turn count, then store the setting for all games."""

    def __init__(
        self,
        writer: StorySummarySettingWriter,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._writer = writer
        self._now = now

    def apply(
        self, request: SetStorySummarySettingRequest
    ) -> OperationResult[StorySummarySetting, StorySummaryError]:
        if not MIN_INTERVAL <= request.interval <= MAX_INTERVAL:
            return Failure(
                StorySummaryError(
                    StorySummaryErrorKind.INVALID_INTERVAL,
                    f"Die Anzahl der Züge muss zwischen {MIN_INTERVAL} und"
                    f" {MAX_INTERVAL} liegen.",
                )
            )
        setting = StorySummarySetting(request.interval, self._now(), request.edited_by)
        try:
            return Success(self._writer.save(setting))
        except StorySummaryStoreError:
            return _store_unavailable()


@dataclass(frozen=True, slots=True)
class StorySummaryOperations:
    get: GetStorySummarySetting
    set: SetStorySummarySetting


class StoredSummaryPolicy:
    """Reads the stored interval anew on every decision.

    Without a stored value, or if it cannot be read, the configured default
    applies; the failed read is recorded.
    """

    def __init__(
        self,
        reader: StorySummarySettingReader,
        default_interval: int,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        if default_interval < MIN_INTERVAL:
            raise ValueError("default_interval muss mindestens 1 sein")
        self._reader = reader
        self._default_interval = default_interval
        self._diagnostics = diagnostics

    def window(
        self, story: StoryState, new_turn: SummarizedTurn
    ) -> SummaryWindow | None:
        return plan_summary_window(story, new_turn, self._interval())

    def _interval(self) -> int:
        try:
            stored = self._reader.load()
        except StorySummaryStoreError:
            self._diagnostics.record(StorySummarySettingUnavailable())
            return self._default_interval
        return self._default_interval if stored is None else stored.interval


__all__ = [
    "GetStorySummarySetting",
    "GetStorySummarySettingRequest",
    "SetStorySummarySetting",
    "SetStorySummarySettingRequest",
    "StoredSummaryPolicy",
    "StorySummaryOperations",
]
