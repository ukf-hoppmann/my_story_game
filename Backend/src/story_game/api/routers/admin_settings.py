"""Admin endpoints for global game settings (role ``admin`` only)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from story_game.application.authentication import VerifiedCaller
from story_game.api.dependencies import ApiDependencies, get_api_dependencies, require_admin
from story_game.api.results import unwrap
from story_game.api.schemas.settings import (
    SceneImageAutomationModel,
    StorySummarySettingModel,
    UpdateSceneImageAutomationRequestModel,
    UpdateStorySummarySettingRequestModel,
    TurnScheduleModel,
    UpdateTurnScheduleRequestModel,
    UpdateWorldTrackingRequestModel,
    WorldTrackingModel,
)
from story_game.application.scene_image_automation import (
    GetSceneImageAutomationRequest,
    SceneImageAutomationOperations,
    SceneImageAutomationSetting,
    SetSceneImageAutomationRequest,
)
from story_game.application.story_summary import (
    GetStorySummarySettingRequest,
    SetStorySummarySettingRequest,
    StorySummaryOperations,
    StorySummarySetting,
)
from story_game.application.turn_schedule import (
    GetTurnScheduleRequest,
    SetTurnScheduleRequest,
    TurnScheduleOperations,
    TurnScheduleSetting,
)
from story_game.application.world_tracking import (
    GetWorldTrackingRequest,
    SetWorldTrackingRequest,
    WorldTrackingOperations,
    WorldTrackingSetting,
)

router = APIRouter(prefix="/api/v1/admin/settings", tags=["admin-settings"])


def _operations(dependencies: ApiDependencies) -> WorldTrackingOperations:
    if dependencies.world_tracking is None:
        raise RuntimeError("Die Einstellung zum Welt-Tracking wurde nicht initialisiert")
    return dependencies.world_tracking


def _to_model(setting: WorldTrackingSetting) -> WorldTrackingModel:
    return WorldTrackingModel(
        enabled=setting.enabled,
        updated_at=setting.updated_at,
        updated_by=setting.updated_by,
    )


@router.get(
    "/world-tracking",
    response_model=WorldTrackingModel,
    summary="Whether world extraction runs at story start and on every turn",
)
def get_world_tracking(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> WorldTrackingModel:
    return _to_model(unwrap(_operations(dependencies).get.apply(GetWorldTrackingRequest())))


@router.put(
    "/world-tracking",
    response_model=WorldTrackingModel,
    summary="Switch world extraction on or off for all games",
)
def update_world_tracking(
    payload: UpdateWorldTrackingRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> WorldTrackingModel:
    editor = admin.username or admin.initiator.subject
    return _to_model(
        unwrap(
            _operations(dependencies).set.apply(
                SetWorldTrackingRequest(payload.enabled, editor)
            )
        )
    )


def _automation(dependencies: ApiDependencies) -> SceneImageAutomationOperations:
    if dependencies.scene_image_automation is None:
        raise RuntimeError("Die Einstellung für automatische Szenenbilder wurde nicht initialisiert")
    return dependencies.scene_image_automation


def _automation_to_model(setting: SceneImageAutomationSetting) -> SceneImageAutomationModel:
    return SceneImageAutomationModel(
        enabled=setting.enabled,
        every_turns=setting.every_turns,
        updated_at=setting.updated_at,
        updated_by=setting.updated_by,
    )


@router.get(
    "/scene-image-automation",
    response_model=SceneImageAutomationModel,
    summary="Whether scene images are created automatically, and after how many turns",
)
def get_scene_image_automation(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> SceneImageAutomationModel:
    return _automation_to_model(
        unwrap(_automation(dependencies).get.apply(GetSceneImageAutomationRequest()))
    )


@router.put(
    "/scene-image-automation",
    response_model=SceneImageAutomationModel,
    summary="Change the automatic scene images for all games",
)
def update_scene_image_automation(
    payload: UpdateSceneImageAutomationRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> SceneImageAutomationModel:
    editor = admin.username or admin.initiator.subject
    return _automation_to_model(
        unwrap(
            _automation(dependencies).set.apply(
                SetSceneImageAutomationRequest(payload.enabled, payload.every_turns, editor)
            )
        )
    )


def _summary(dependencies: ApiDependencies) -> StorySummaryOperations:
    if dependencies.story_summary is None:
        raise RuntimeError("Die Einstellung zur Zusammenfassung wurde nicht initialisiert")
    return dependencies.story_summary


def _summary_to_model(setting: StorySummarySetting) -> StorySummarySettingModel:
    return StorySummarySettingModel(
        interval=setting.interval,
        updated_at=setting.updated_at,
        updated_by=setting.updated_by,
    )


def _turn_schedule(dependencies: ApiDependencies) -> TurnScheduleOperations:
    if dependencies.turn_schedule is None:
        raise RuntimeError("Die Einstellung zum Ablauf eines Zugs wurde nicht initialisiert")
    return dependencies.turn_schedule


def _turn_schedule_to_model(setting: TurnScheduleSetting) -> TurnScheduleModel:
    return TurnScheduleModel(
        max_parallel_calls=setting.max_parallel_calls,
        summary_alongside_extraction=setting.summary_alongside_extraction,
        updated_at=setting.updated_at,
        updated_by=setting.updated_by,
    )


@router.get(
    "/story-summary",
    response_model=StorySummarySettingModel,
    summary="After how many turns the story is summarized",
)
def get_story_summary_setting(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> StorySummarySettingModel:
    return _summary_to_model(
        unwrap(_summary(dependencies).get.apply(GetStorySummarySettingRequest()))
    )


@router.get(
    "/turn-schedule",
    response_model=TurnScheduleModel,
    summary="How many model calls of a turn overlap, and whether the summary is one of them",
)
def get_turn_schedule(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> TurnScheduleModel:
    return _turn_schedule_to_model(
        unwrap(_turn_schedule(dependencies).get.apply(GetTurnScheduleRequest()))
    )


@router.put(
    "/story-summary",
    response_model=StorySummarySettingModel,
    summary="Change the summary interval for all games",
)
def update_story_summary_setting(
    payload: UpdateStorySummarySettingRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> StorySummarySettingModel:
    editor = admin.username or admin.initiator.subject
    return _summary_to_model(
        unwrap(
            _summary(dependencies).set.apply(
                SetStorySummarySettingRequest(payload.interval, editor)
            )
        )
    )


@router.put(
    "/turn-schedule",
    response_model=TurnScheduleModel,
    summary="Change which model calls of a turn overlap, for all games",
)
def update_turn_schedule(
    payload: UpdateTurnScheduleRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> TurnScheduleModel:
    editor = admin.username or admin.initiator.subject
    return _turn_schedule_to_model(
        unwrap(
            _turn_schedule(dependencies).set.apply(
                SetTurnScheduleRequest(
                    payload.max_parallel_calls, payload.summary_alongside_extraction, editor
                )
            )
        )
    )
