"""Reading and changing the summary interval."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.story_summary import (
    GetStorySummarySetting,
    GetStorySummarySettingRequest,
    SetStorySummarySetting,
    SetStorySummarySettingRequest,
    StorySummaryErrorKind,
    StorySummarySetting,
    StorySummaryStoreError,
)
from tests.application.story_summary_double import InMemoryStorySummarySettingStore

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)


def test_the_configured_default_applies_until_something_is_stored() -> None:
    operation = GetStorySummarySetting(InMemoryStorySummarySettingStore(), 4)

    assert operation.apply(GetStorySummarySettingRequest()) == Success(
        StorySummarySetting(4)
    )


@pytest.mark.parametrize("interval", [1, 20])
def test_the_limits_are_stored_with_time_and_editor(interval: int) -> None:
    store = InMemoryStorySummarySettingStore()

    result = SetStorySummarySetting(store, now=lambda: NOW).apply(
        SetStorySummarySettingRequest(interval, "testadmin")
    )

    expected = StorySummarySetting(interval, NOW, "testadmin")
    assert result == Success(expected)
    assert store.stored == expected


@pytest.mark.parametrize("interval", [-1, 0, 21])
def test_values_outside_the_range_are_refused(interval: int) -> None:
    store = InMemoryStorySummarySettingStore()

    result = SetStorySummarySetting(store).apply(
        SetStorySummarySettingRequest(interval, "testadmin")
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StorySummaryErrorKind.INVALID_INTERVAL
    assert store.stored is None


def test_an_unavailable_store_is_a_typed_failure() -> None:
    store = InMemoryStorySummarySettingStore()
    store.fail_with = StorySummaryStoreError("weg")

    read = GetStorySummarySetting(store, 1).apply(GetStorySummarySettingRequest())
    written = SetStorySummarySetting(store).apply(
        SetStorySummarySettingRequest(2, "testadmin")
    )

    for result in (read, written):
        assert isinstance(result, Failure)
        assert result.error.kind is StorySummaryErrorKind.STORE_UNAVAILABLE
