"""Transport shapes for the scene-image endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from story_game.application.scene_image import SceneImageStatus

from .common import APIModel


class CreateSceneImageModel(BaseModel):
    """Optional body of the create request.

    Only the turn can be chosen; every other field is ignored on purpose, the
    image plan is the admin's decision and never the caller's.
    """

    model_config = ConfigDict(extra="ignore")

    turn_sequence: int | None = Field(
        default=None,
        ge=0,
        description="Turn the image is for (0 = opening); omitted: the latest turn.",
    )


class SceneImageLoraModel(APIModel):
    file: str
    weight: float
    trigger_words: list[str] = Field(default_factory=list)


class SceneImageModel(APIModel):
    image_id: UUID
    run_id: UUID
    turn_sequence: int
    status: SceneImageStatus
    model: str | None
    refine: bool
    refine_model: str | None
    refine_strength: float
    prompt_style: str | None = None
    loras: list[SceneImageLoraModel] = Field(default_factory=list)
    width: int
    height: int
    seed: int
    prompt: str | None
    compact_prompt: str | None
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None


class SceneImageListModel(APIModel):
    images: list[SceneImageModel]


class SceneImageCapabilitiesModel(APIModel):
    """What the UI needs to decide whether to offer the button."""

    enabled: bool
    turn_window: int | None = None


__all__ = [
    "CreateSceneImageModel",
    "SceneImageCapabilitiesModel",
    "SceneImageLoraModel",
    "SceneImageListModel",
    "SceneImageModel",
]
