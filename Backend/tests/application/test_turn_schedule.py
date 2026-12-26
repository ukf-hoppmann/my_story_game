from __future__ import annotations

from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.diagnostics import TurnScheduleSettingUnavailable
from story_game.application.turn_schedule import (
    MAX_PARALLEL_CALLS,
    GetTurnSchedule,
    GetTurnScheduleRequest,
    SetTurnSchedule,
    SetTurnScheduleRequest,
    StoredTurnSchedulePolicy,
    TurnScheduleErrorKind,
    TurnScheduleSetting,
    TurnScheduleStoreError,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.turn_schedule_double import InMemoryTurnScheduleStore

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
DEFAULT = TurnScheduleSetting(max_parallel_calls=3, summary_alongside_extraction=True)


def _set(store: InMemoryTurnScheduleStore, calls: int, alongside: bool):  # type: ignore[no-untyped-def]
    return SetTurnSchedule(store, now=lambda: NOW).apply(
        SetTurnScheduleRequest(calls, alongside, "testadmin")
    )


def test_without_a_stored_setting_three_calls_run_with_the_summary_alongside() -> None:
    result = GetTurnSchedule(InMemoryTurnScheduleStore()).apply(GetTurnScheduleRequest())

    assert result == Success(DEFAULT)


def test_setting_the_schedule_stores_values_editor_and_time() -> None:
    store = InMemoryTurnScheduleStore()

    result = _set(store, 2, False)

    expected = TurnScheduleSetting(2, False, NOW, "testadmin")
    assert result == Success(expected)
    assert GetTurnSchedule(store).apply(GetTurnScheduleRequest()) == Success(expected)


@pytest.mark.parametrize("calls", [1, MAX_PARALLEL_CALLS])
def test_the_limits_are_allowed(calls: int) -> None:
    assert isinstance(_set(InMemoryTurnScheduleStore(), calls, True), Success)


@pytest.mark.parametrize("calls", [-1, 0, MAX_PARALLEL_CALLS + 1])
def test_a_number_outside_the_limits_is_refused_and_not_stored(calls: int) -> None:
    store = InMemoryTurnScheduleStore()

    result = _set(store, calls, True)

    assert isinstance(result, Failure)
    assert result.error.kind is TurnScheduleErrorKind.INVALID_MAX_PARALLEL_CALLS
    assert store.stored is None


def test_a_store_failure_becomes_a_typed_failure() -> None:
    store = InMemoryTurnScheduleStore()
    store.fail_with = TurnScheduleStoreError("kaputt")

    read = GetTurnSchedule(store).apply(GetTurnScheduleRequest())
    written = _set(store, 3, True)

    assert isinstance(read, Failure)
    assert read.error.kind is TurnScheduleErrorKind.STORE_UNAVAILABLE
    assert isinstance(written, Failure)
    assert written.error.kind is TurnScheduleErrorKind.STORE_UNAVAILABLE


@pytest.mark.parametrize(
    ("calls", "alongside", "expected"),
    [(1, True, False), (2, True, True), (3, False, False)],
)
def test_with_one_call_at_a_time_nothing_runs_alongside(calls, alongside, expected) -> None:
    assert TurnScheduleSetting(calls, alongside).summary_runs_alongside is expected


def test_the_policy_follows_the_stored_setting_on_every_call() -> None:
    store = InMemoryTurnScheduleStore()
    policy = StoredTurnSchedulePolicy(store)

    assert policy.schedule() == DEFAULT
    store.stored = TurnScheduleSetting(1, False, NOW, "a")
    assert policy.schedule() == store.stored


def test_the_policy_falls_back_to_the_default_when_the_store_fails() -> None:
    store = InMemoryTurnScheduleStore()
    store.fail_with = TurnScheduleStoreError("kaputt")
    diagnostics = FakeDiagnosticsLog()

    assert StoredTurnSchedulePolicy(store, diagnostics).schedule() == DEFAULT
    assert diagnostics.recorded == [TurnScheduleSettingUnavailable()]
