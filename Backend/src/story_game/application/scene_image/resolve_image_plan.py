"""Leaf: turn the admin's setting and the catalog into one image's plan."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.image_catalog import (
    ImageCatalogReader,
    ImageCatalogStoreError,
    ImageGenerationSetting,
    ImageGenerationSettingReader,
    ImageLoraEntry,
    ImageModelEntry,
    ImageSettingStoreError,
    PromptStyle,
    validate_image_generation_setting,
)

from .errors import SceneImageError, SceneImageErrorKind
from .models import ImageGenerationPlan, PlannedLora, PlannedRefine, SceneImageDefaults


@dataclass(frozen=True, slots=True)
class ResolveImageGenerationPlanRequest:
    seed: int


class ResolveImageGenerationPlan:
    """Resolve what one image is made of; no model or provider call happens here.

    Without a saved setting the configured defaults apply (a model name, no
    LoRAs, sentence prompts). With one, every reference is checked against the
    catalog again, because the catalog can change after the setting was saved.
    A negative prompt is planned only for a model with guidance above 0:
    models without guidance ignore it, so sending it would only mislead.
    """

    def __init__(
        self,
        settings: ImageGenerationSettingReader,
        catalog: ImageCatalogReader,
        defaults: SceneImageDefaults,
    ) -> None:
        self._settings = settings
        self._catalog = catalog
        self._defaults = defaults

    def apply(
        self, request: ResolveImageGenerationPlanRequest
    ) -> OperationResult[ImageGenerationPlan, SceneImageError]:
        try:
            active = self._settings.active()
            if active is None:
                return Success(self._fallback(request.seed))
            models = self._catalog.list_models()
            loras = self._catalog.list_loras()
        except (ImageSettingStoreError, ImageCatalogStoreError):
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.STORE_UNAVAILABLE,
                    "Die Bild-Einstellung konnte nicht gelesen werden.",
                )
            )
        setting = active.setting
        if validate_image_generation_setting(setting, models, loras):
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.CONFIGURATION,
                    "Die Bild-Einstellung passt nicht mehr zum Katalog.",
                )
            )
        return Success(self._plan(setting, models, loras, request.seed))

    def _plan(
        self,
        setting: ImageGenerationSetting,
        models: tuple[ImageModelEntry, ...],
        loras: tuple[ImageLoraEntry, ...],
        seed: int,
    ) -> ImageGenerationPlan:
        by_key = {model.key: model for model in models}
        by_file = {lora.file: lora for lora in loras}
        model = by_key[setting.model_key]
        refine = None
        if setting.refine_enabled and setting.refine_model_key is not None:
            refine_model = by_key[setting.refine_model_key]
            refine = PlannedRefine(
                refine_model.adapter_name,
                setting.refine_strength,
                setting.refine_negative_prompt if _uses_negative_prompt(refine_model) else None,
            )
        return ImageGenerationPlan(
            model=model.adapter_name,
            prompt_style=model.prompt_style,
            loras=tuple(
                PlannedLora(item.file, item.weight, item.trigger_words or by_file[item.file].trigger_words)
                for item in setting.loras
            ),
            negative_prompt=setting.negative_prompt if _uses_negative_prompt(model) else None,
            refine=refine,
            width=self._defaults.width,
            height=self._defaults.height,
            seed=seed,
        )

    def _fallback(self, seed: int) -> ImageGenerationPlan:
        defaults = self._defaults
        refine = (
            PlannedRefine(
                defaults.refine_model, defaults.refine_strength, defaults.refine_negative_prompt
            )
            if defaults.refine and defaults.refine_model
            else None
        )
        return ImageGenerationPlan(
            model=defaults.model,
            prompt_style=PromptStyle.SENTENCES,
            loras=(),
            negative_prompt=defaults.negative_prompt,
            refine=refine,
            width=defaults.width,
            height=defaults.height,
            seed=seed,
        )


def _uses_negative_prompt(model: ImageModelEntry) -> bool:
    return model.guidance is not None and model.guidance > 0


__all__ = ["ResolveImageGenerationPlan", "ResolveImageGenerationPlanRequest"]
