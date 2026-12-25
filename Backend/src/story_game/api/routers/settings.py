"""Read-only game settings every signed-in player may see."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from story_game.api.dependencies import (
    ApiDependencies,
    get_api_dependencies,
    get_current_initiator,
)
from story_game.api.results import unwrap
from story_game.api.schemas.settings import (
    SceneImageAutomationRuleModel,
    WorldTrackingStatusModel,
)
from story_game.application import RunInitiator
from story_game.application.scene_image_automation import GetSceneImageAutomationRequest
from story_game.application.world_tracking import GetWorldTrackingRequest

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


@router.get(
    "/world-tracking",
    response_model=WorldTrackingStatusModel,
    summary="Whether world tracking is on, so the play screen can say so",
)
def world_tracking_status(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> WorldTrackingStatusModel:
    if dependencies.world_tracking is None:
        raise RuntimeError("Die Einstellung zum Welt-Tracking wurde nicht initialisiert")
    setting = unwrap(dependencies.world_tracking.get.apply(GetWorldTrackingRequest()))
    return WorldTrackingStatusModel(enabled=setting.enabled)


@router.get(
    "/scene-image-automation",
    response_model=SceneImageAutomationRuleModel,
    summary="Whether, and after how many turns, the play screen creates a scene image",
)
def scene_image_automation_rule(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SceneImageAutomationRuleModel:
    if dependencies.scene_image_automation is None:
        raise RuntimeError("Die Einstellung für automatische Szenenbilder wurde nicht initialisiert")
    setting = unwrap(
        dependencies.scene_image_automation.get.apply(GetSceneImageAutomationRequest())
    )
    return SceneImageAutomationRuleModel(
        enabled=setting.enabled, every_turns=setting.every_turns
    )
