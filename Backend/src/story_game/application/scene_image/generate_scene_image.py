"""Workflow: write the image prompt(s), render, and store the result."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog

from .compose_image_prompt import ComposeImagePrompt, ComposeImagePromptRequest
from .errors import SceneImageError, SceneImageErrorKind
from .models import SceneImageContent, SceneImageJob, SceneImageRecord
from .ports import SceneImageStoreError, SceneImageWriter
from .render_image import RenderImage, RenderImageRequest


class GenerateSceneImage:
    """Top-Level Composite for one accepted job: prompts, render, store.

    The sequence is explicit, nothing is retried automatically, and there is
    deliberately no transaction around it (it contains model and provider
    calls). Every expected failure is written to the image record, so the
    caller can read it later; the returned ``Failure`` is for logging only.
    """

    def __init__(
        self,
        compose_prompt: ComposeImagePrompt,
        render: RenderImage,
        writer: SceneImageWriter,
        now: Callable[[], datetime],
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._compose_prompt = compose_prompt
        self._render = render
        self._writer = writer
        self._now = now
        self._diagnostics = diagnostics

    def apply(self, job: SceneImageJob) -> OperationResult[SceneImageRecord, SceneImageError]:
        outcome = self._run(job)
        if isinstance(outcome, Failure):
            self._record_failure(job, outcome.error)
        return outcome

    def _run(self, job: SceneImageJob) -> OperationResult[SceneImageRecord, SceneImageError]:
        record = job.record
        prompts = self._compose_prompt.apply(ComposeImagePromptRequest(job))
        if isinstance(prompts, Failure):
            return prompts

        try:
            self._writer.save_prompts(
                record.image_id, prompts.data.prompt, prompts.data.compact_prompt
            )
        except SceneImageStoreError:
            return _failure(
                SceneImageErrorKind.STORE_UNAVAILABLE,
                "Der Bildprompt konnte nicht gespeichert werden.",
            )

        rendered = self._render.apply(RenderImageRequest(record, prompts.data))
        if isinstance(rendered, Failure):
            return rendered
        try:
            self._writer.complete(
                record.image_id,
                SceneImageContent(rendered.data.data, rendered.data.content_type),
                self._now(),
            )
        except SceneImageStoreError:
            return _failure(
                SceneImageErrorKind.STORE_UNAVAILABLE,
                "Das Bild konnte nicht gespeichert werden.",
            )
        return Success(record)

    def _record_failure(self, job: SceneImageJob, error: SceneImageError) -> None:
        if error.kind is SceneImageErrorKind.STORE_UNAVAILABLE:
            return
        try:
            self._writer.fail(job.record.image_id, error.message, self._now())
        except SceneImageStoreError:
            self._diagnostics.trace(
                "generate_scene_image.failure_not_recorded", image_id=str(job.record.image_id)
            )


def _failure(kind: SceneImageErrorKind, message: str) -> Failure[SceneImageError]:
    return Failure(SceneImageError(kind, message))


__all__ = ["GenerateSceneImage"]
