"""HTTP endpoints for scene images of a run."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Response, status

from story_game.api.dependencies import (
    ApiDependencies,
    get_api_dependencies,
    get_current_initiator,
)
from story_game.api.results import OperationFailed, unwrap
from story_game.api.schemas.scene_images import (
    CreateSceneImageModel,
    SceneImageCapabilitiesModel,
    SceneImageLoraModel,
    SceneImageListModel,
    SceneImageModel,
)
from story_game.application import RunInitiator
from story_game.application.scene_image import (
    ArchiveSceneImageRequest,
    ListSceneImagesRequest,
    LoadSceneImageContentRequest,
    LoadSceneImageRequest,
    ReadSceneImageCapabilitiesRequest,
    RequestSceneImageRequest,
    SceneImageError,
    SceneImageErrorKind,
    SceneImageOperations,
    SceneImageRecord,
)
from story_game.domain import StableId

router = APIRouter(tags=["scene-images"])


def _operations(dependencies: ApiDependencies) -> SceneImageOperations:
    if dependencies.scene_images is None:
        raise OperationFailed(
            SceneImageError(
                SceneImageErrorKind.DISABLED,
                "Szenenbilder sind in dieser Installation nicht aktiviert.",
            )
        )
    return dependencies.scene_images


def _to_model(record: SceneImageRecord) -> SceneImageModel:
    return SceneImageModel(
        image_id=record.image_id.value,
        run_id=record.run_id.value,
        turn_sequence=record.turn_sequence,
        status=record.status,
        model=record.model,
        refine=record.refine,
        refine_model=record.refine_model,
        refine_strength=record.refine_strength,
        prompt_style=record.prompt_style.value,
        loras=[
            SceneImageLoraModel(
                file=lora.file, weight=lora.weight, trigger_words=list(lora.trigger_words)
            )
            for lora in record.loras
        ],
        width=record.width,
        height=record.height,
        seed=record.seed,
        prompt=record.prompt,
        compact_prompt=record.compact_prompt,
        error_message=record.error_message,
        created_at=record.created_at,
        completed_at=record.completed_at,
    )


@router.get(
    "/api/v1/scene-images/capabilities",
    response_model=SceneImageCapabilitiesModel,
    summary="Report whether scene images are enabled",
)
def scene_image_capabilities(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SceneImageCapabilitiesModel:
    if dependencies.scene_images is None:
        return SceneImageCapabilitiesModel(enabled=False)
    capabilities = unwrap(
        dependencies.scene_images.capabilities.apply(ReadSceneImageCapabilitiesRequest())
    )
    return SceneImageCapabilitiesModel(
        enabled=capabilities.enabled, turn_window=capabilities.turn_window
    )


@router.post(
    "/api/v1/runs/{run_id}/scene-images",
    response_model=SceneImageModel,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start generating a scene image for a turn (default: the latest)",
)
def create_scene_image(
    run_id: Annotated[UUID, Path()],
    background_tasks: BackgroundTasks,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
    body: CreateSceneImageModel | None = None,
) -> SceneImageModel:
    operations = _operations(dependencies)
    turn_sequence = None if body is None else body.turn_sequence
    requested = unwrap(
        operations.request.apply(
            RequestSceneImageRequest(StableId(run_id), initiator, turn_sequence)
        )
    )
    if requested.job is not None:
        background_tasks.add_task(operations.generate.apply, requested.job)
    return _to_model(requested.record)


@router.get(
    "/api/v1/runs/{run_id}/scene-images",
    response_model=SceneImageListModel,
    summary="List a run's scene images, newest first",
)
def list_scene_images(
    run_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SceneImageListModel:
    records = unwrap(
        _operations(dependencies).list.apply(ListSceneImagesRequest(StableId(run_id), initiator))
    )
    return SceneImageListModel(images=[_to_model(record) for record in records])


@router.get(
    "/api/v1/runs/{run_id}/scene-images/{image_id}",
    response_model=SceneImageModel,
    summary="Load one scene image's status and prompts",
)
def load_scene_image(
    run_id: Annotated[UUID, Path()],
    image_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> SceneImageModel:
    record = unwrap(
        _operations(dependencies).load.apply(
            LoadSceneImageRequest(StableId(run_id), StableId(image_id), initiator)
        )
    )
    return _to_model(record)


@router.delete(
    "/api/v1/runs/{run_id}/scene-images/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Move a scene image to the trash (archive it)",
)
def archive_scene_image(
    run_id: Annotated[UUID, Path()],
    image_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> Response:
    unwrap(
        _operations(dependencies).archive.apply(
            ArchiveSceneImageRequest(StableId(run_id), StableId(image_id), initiator)
        )
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/api/v1/runs/{run_id}/scene-images/{image_id}/content",
    response_class=Response,
    responses={200: {"content": {"image/*": {}}}},
    summary="Download a finished scene image",
)
def load_scene_image_content(
    run_id: Annotated[UUID, Path()],
    image_id: Annotated[UUID, Path()],
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    initiator: Annotated[RunInitiator, Depends(get_current_initiator)],
) -> Response:
    content = unwrap(
        _operations(dependencies).content.apply(
            LoadSceneImageContentRequest(StableId(run_id), StableId(image_id), initiator)
        )
    )
    return Response(content=content.data, media_type=content.content_type)
