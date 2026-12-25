from __future__ import annotations

from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.scene_image_automation import (
    MAX_EVERY_TURNS,
    GetSceneImageAutomation,
    GetSceneImageAutomationRequest,
    SceneImageAutomationErrorKind,
    SceneImageAutomationSetting,
    SceneImageAutomationStoreError,
    SetSceneImageAutomation,
    SetSceneImageAutomationRequest,
)
from tests.application.scene_image_automation_double import InMemorySceneImageAutomationStore

NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)


def _set(store: InMemorySceneImageAutomationStore, enabled: bool, every_turns: int):  # type: ignore[no-untyped-def]
    return SetSceneImageAutomation(store, now=lambda: NOW).apply(
        SetSceneImageAutomationRequest(enabled, every_turns, "testadmin")
    )


def test_without_a_stored_setting_the_automation_is_off_with_five_turns() -> None:
    result = GetSceneImageAutomation(InMemorySceneImageAutomationStore()).apply(
        GetSceneImageAutomationRequest()
    )

    assert result == Success(SceneImageAutomationSetting(enabled=False, every_turns=5))


def test_setting_the_automation_stores_values_editor_and_time() -> None:
    store = InMemorySceneImageAutomationStore()

    result = _set(store, True, 3)

    expected = SceneImageAutomationSetting(True, 3, NOW, "testadmin")
    assert result == Success(expected)
    assert GetSceneImageAutomation(store).apply(GetSceneImageAutomationRequest()) == Success(
        expected
    )


@pytest.mark.parametrize("every_turns", [1, MAX_EVERY_TURNS])
def test_the_limits_of_the_turn_count_are_allowed(every_turns: int) -> None:
    assert isinstance(_set(InMemorySceneImageAutomationStore(), True, every_turns), Success)


@pytest.mark.parametrize("every_turns", [-1, 0, MAX_EVERY_TURNS + 1])
def test_a_turn_count_outside_the_limits_is_refused_and_not_stored(every_turns: int) -> None:
    store = InMemorySceneImageAutomationStore()

    result = _set(store, True, every_turns)

    assert isinstance(result, Failure)
    assert result.error.kind is SceneImageAutomationErrorKind.INVALID_EVERY_TURNS
    assert store.stored is None


def test_a_store_failure_becomes_a_typed_failure() -> None:
    store = InMemorySceneImageAutomationStore()
    store.fail_with = SceneImageAutomationStoreError("kaputt")

    read = GetSceneImageAutomation(store).apply(GetSceneImageAutomationRequest())
    written = _set(store, True, 3)

    assert isinstance(read, Failure)
    assert read.error.kind is SceneImageAutomationErrorKind.STORE_UNAVAILABLE
    assert isinstance(written, Failure)
    assert written.error.kind is SceneImageAutomationErrorKind.STORE_UNAVAILABLE
