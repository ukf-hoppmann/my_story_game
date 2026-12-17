from __future__ import annotations

from datetime import UTC, datetime, timedelta

from story_game.application.contracts import Failure, Success
from story_game.application.image_catalog import (
    GetImageGenerationSetting,
    GetImageGenerationSettingRequest,
    ImageGenerationSetting,
    ImageGenerationSettingVersion,
    ImageLoraEntry,
    ImageModelEntry,
    ImageSettingError,
    ImageSettingErrorKind,
    ImageSettingStoreError,
    ListImageGenerationSettingHistory,
    ListImageGenerationSettingHistoryRequest,
    PromptStyle,
    SelectedLora,
    UpdateImageGenerationSetting,
    UpdateImageGenerationSettingRequest,
)
from story_game.domain import StableId

MODEL = ImageModelEntry("m.modal", "M", "m", PromptStyle.TAGS, lora_kind="sdxl")
LORA = ImageLoraEntry("a.safetensors", "A", "sdxl", 0.8, ("m.modal",))
START = datetime(2026, 12, 17, tzinfo=UTC)


class FakeCatalog:
    def list_models(self):
        return (MODEL,)

    def list_loras(self):
        return (LORA,)


class FakeSettingStore:
    def __init__(self) -> None:
        self.versions: list[ImageGenerationSettingVersion] = []
        self.broken = False

    def active(self):
        self._check()
        return next((v for v in self.versions if v.is_active), None)

    def history(self):
        self._check()
        return tuple(sorted(self.versions, key=lambda v: v.created_at, reverse=True))

    def append(self, new):
        self._check()
        self.versions = [
            ImageGenerationSettingVersion(v.version_id, v.setting, v.created_at, v.created_by, False)
            for v in self.versions
        ]
        version = ImageGenerationSettingVersion(
            new.version_id, new.setting, new.created_at, new.created_by, True
        )
        self.versions.append(version)
        return version

    def _check(self) -> None:
        if self.broken:
            raise ImageSettingStoreError("down")


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        self.now += timedelta(minutes=1)
        return self.now


def build():
    store, clock = FakeSettingStore(), Clock()
    update = UpdateImageGenerationSetting(FakeCatalog(), store, store, StableId.new, clock)
    return store, update


def request(**fields):
    return UpdateImageGenerationSettingRequest(
        ImageGenerationSetting(**{"model_key": "m.modal", **fields}), "admin"
    )


def test_nothing_is_stored_before_the_first_save() -> None:
    store, _ = build()

    assert GetImageGenerationSetting(store).apply(GetImageGenerationSettingRequest()) == Success(None)


def test_a_valid_setting_becomes_the_active_version_with_the_editor() -> None:
    store, update = build()

    result = update.apply(request(loras=(SelectedLora("a.safetensors", 1.0),), negative_prompt="  bad  "))

    assert isinstance(result, Success)
    assert result.data.is_active and result.data.created_by == "admin"
    assert result.data.setting.negative_prompt == "bad"
    assert result.data.setting.loras == (SelectedLora("a.safetensors", 1.0),)
    assert GetImageGenerationSetting(store).apply(GetImageGenerationSettingRequest()) == Success(result.data)


def test_a_new_version_deactivates_the_old_and_the_history_lists_newest_first() -> None:
    store, update = build()
    first = update.apply(request()).data
    second = update.apply(request(refine_strength=0.5)).data

    history = ListImageGenerationSettingHistory(store).apply(
        ListImageGenerationSettingHistoryRequest()
    )

    assert [v.version_id for v in history.data] == [second.version_id, first.version_id]
    assert [v.is_active for v in history.data] == [True, False]


def test_the_first_problem_is_returned_and_nothing_is_stored() -> None:
    store, update = build()

    result = update.apply(request(model_key="nope.modal", max_loras=0))

    assert isinstance(result, Failure)
    assert result.error == ImageSettingError(ImageSettingErrorKind.UNKNOWN_MODEL, result.error.message)
    assert store.versions == []


def test_store_failures_become_typed_failures() -> None:
    store, update = build()
    store.broken = True

    saved = update.apply(request())
    read = GetImageGenerationSetting(store).apply(GetImageGenerationSettingRequest())
    listed = ListImageGenerationSettingHistory(store).apply(ListImageGenerationSettingHistoryRequest())

    for result in (saved, read, listed):
        assert result.error.kind is ImageSettingErrorKind.STORE_UNAVAILABLE
