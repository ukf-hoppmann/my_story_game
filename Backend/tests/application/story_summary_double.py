"""In-memory stand-in for the summary setting, shared by several tests."""

from __future__ import annotations

from story_game.application.story_summary import (
    StorySummarySetting,
    StorySummaryStoreError,
    StoredSummaryPolicy,
)


class InMemoryStorySummarySettingStore:
    """Reader and writer in one: holds at most one stored setting."""

    def __init__(self, stored: StorySummarySetting | None = None) -> None:
        self.stored = stored
        self.fail_with: StorySummaryStoreError | None = None

    def load(self) -> StorySummarySetting | None:
        self._maybe_fail()
        return self.stored

    def save(self, setting: StorySummarySetting) -> StorySummarySetting:
        self._maybe_fail()
        self.stored = setting
        return setting

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with


def fixed_interval_policy(interval: int) -> StoredSummaryPolicy:
    """The real policy on a store that holds nothing, so ``interval`` applies."""
    return StoredSummaryPolicy(InMemoryStorySummarySettingStore(), interval)
