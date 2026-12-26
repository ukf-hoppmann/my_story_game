"""Leaf: render the prepared image prompts into image bytes."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog

from .compose_image_prompt import ComposedImagePrompts
from .errors import SceneImageError, SceneImageErrorKind
from .models import (
    ImageRefinement,
    ImageRenderRequest,
    RenderedImage,
    RenderLora,
    SceneImageRecord,
)
from .ports import SceneImageRenderer


@dataclass(frozen=True, slots=True)
class RenderImageRequest:
    record: SceneImageRecord
    prompts: ComposedImagePrompts


class RenderImage:
    """One provider call; a compact prompt turns on the refinement stage."""

    def __init__(
        self,
        renderer: SceneImageRenderer,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._renderer = renderer
        self._diagnostics = diagnostics

    def apply(
        self, request: RenderImageRequest
    ) -> OperationResult[RenderedImage, SceneImageError]:
        record = request.record
        compact_prompt = request.prompts.compact_prompt
        self._diagnostics.trace("generate_scene_image.render", refine=record.refine)
        rendered = self._renderer.render(
            ImageRenderRequest(
                prompt=request.prompts.prompt,
                seed=record.seed,
                width=record.width,
                height=record.height,
                model=record.model,
                loras=tuple(RenderLora(lora.file, lora.weight) for lora in record.loras),
                negative_prompt=record.negative_prompt,
                refinement=(
                    ImageRefinement(
                        compact_prompt,
                        record.refine_model,
                        record.refine_strength,
                        record.refine_negative_prompt,
                    )
                    if compact_prompt is not None
                    else None
                ),
                account_id=record.account_id,
            )
        )
        if isinstance(rendered, Failure):
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.RENDER_FAILED,
                    f"Das Bild konnte nicht erzeugt werden: {rendered.error.message}",
                )
            )
        return Success(rendered.data)


__all__ = ["RenderImage", "RenderImageRequest"]
