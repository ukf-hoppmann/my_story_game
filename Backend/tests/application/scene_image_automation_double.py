"""In-memory stand-in for the scene-image automation setting, shared by several tests."""

from __future__ import annotations

from story_game.application.scene_image_automation import (
    SceneImageAutomationSetting,
    SceneImageAutomationStoreError,
)


class InMemorySceneImageAutomationStore:
    """Reader and writer in one: holds at most one stored setting."""

    def __init__(self, stored: SceneImageAutomationSetting | None = None) -> None:
        self.stored = stored
        self.fail_with: SceneImageAutomationStoreError | None = None

    def load(self) -> SceneImageAutomationSetting | None:
        self._maybe_fail()
        return self.stored

    def save(self, setting: SceneImageAutomationSetting) -> SceneImageAutomationSetting:
        self._maybe_fail()
        self.stored = setting
        return setting

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with
