"""Transport shapes for the global game settings."""

from __future__ import annotations

from datetime import datetime

from .common import APIModel


class WorldTrackingModel(APIModel):
    """Whether world Extraction runs; ``updated_*`` is empty until first changed."""

    enabled: bool
    updated_at: datetime | None = None
    updated_by: str | None = None


class UpdateWorldTrackingRequestModel(APIModel):
    enabled: bool


class WorldTrackingStatusModel(APIModel):
    """What every player may know: only whether world tracking is on."""

    enabled: bool


class StorySummarySettingModel(APIModel):
    """Summarize every ``interval`` turns; ``updated_*`` is empty until first changed."""

    interval: int
    updated_at: datetime | None = None
    updated_by: str | None = None


class TurnScheduleModel(APIModel):
    """Which model calls of a turn overlap; ``updated_*`` is empty until first changed."""

    max_parallel_calls: int
    summary_alongside_extraction: bool
    updated_at: datetime | None = None
    updated_by: str | None = None


class UpdateStorySummarySettingRequestModel(APIModel):
    interval: int


class UpdateTurnScheduleRequestModel(APIModel):
    max_parallel_calls: int
    summary_alongside_extraction: bool


class SceneImageAutomationModel(APIModel):
    """Automatic scene images; ``updated_*`` is empty until first changed."""

    enabled: bool
    every_turns: int
    updated_at: datetime | None = None
    updated_by: str | None = None


class UpdateSceneImageAutomationRequestModel(APIModel):
    enabled: bool
    every_turns: int


class SceneImageAutomationRuleModel(APIModel):
    """What the play screen needs to decide whether an image is due."""

    enabled: bool
    every_turns: int
