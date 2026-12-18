"""Rules a stored image-generation setting must satisfy against the catalog."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from .models import (
    DEFAULT_MAX_WEIGHT,
    DEFAULT_MIN_WEIGHT,
    MAX_LORAS_LIMIT,
    MAX_REFINE_STRENGTH,
    MIN_REFINE_STRENGTH,
    ImageGenerationSetting,
    ImageLoraEntry,
    ImageModelEntry,
)

MAX_NEGATIVE_PROMPT_LENGTH = 2000


class ImageSettingErrorKind(StrEnum):
    UNKNOWN_MODEL = "unknown_model"
    UNKNOWN_LORA = "unknown_lora"
    LORA_NOT_COMPATIBLE = "lora_not_compatible"
    WEIGHT_OUT_OF_RANGE = "weight_out_of_range"
    UNKNOWN_TRIGGER_WORD = "unknown_trigger_word"
    DUPLICATE_LORA = "duplicate_lora"
    TOO_MANY_LORAS = "too_many_loras"
    INVALID_MAX_LORAS = "invalid_max_loras"
    INVALID_REFINE = "invalid_refine"
    INVALID_VALUE = "invalid_value"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class ImageSettingProblem:
    kind: ImageSettingErrorKind
    message: str


def normalize_image_generation_setting(setting: ImageGenerationSetting) -> ImageGenerationSetting:
    """Trim the negative prompts; an empty one means "none"."""
    return replace(
        setting,
        negative_prompt=_blank_to_none(setting.negative_prompt),
        refine_negative_prompt=_blank_to_none(setting.refine_negative_prompt),
    )


def validate_image_generation_setting(
    setting: ImageGenerationSetting,
    models: Sequence[ImageModelEntry],
    loras: Sequence[ImageLoraEntry],
) -> tuple[ImageSettingProblem, ...]:
    """Every rule violation, in rule order; empty means the setting is valid."""
    problems: list[ImageSettingProblem] = []
    models_by_key = {model.key: model for model in models}
    loras_by_file = {lora.file: lora for lora in loras}

    model = models_by_key.get(setting.model_key)
    if model is None:
        problems.append(_problem(ImageSettingErrorKind.UNKNOWN_MODEL, f"Das Bildmodell {setting.model_key} gibt es nicht im Katalog."))

    if not 1 <= setting.max_loras <= MAX_LORAS_LIMIT:
        problems.append(
            _problem(
                ImageSettingErrorKind.INVALID_MAX_LORAS,
                f"Die Höchstzahl der LoRAs muss zwischen 1 und {MAX_LORAS_LIMIT} liegen.",
            )
        )
    elif len(setting.loras) > setting.max_loras:
        problems.append(
            _problem(
                ImageSettingErrorKind.TOO_MANY_LORAS,
                f"Es sind {len(setting.loras)} LoRAs gewählt, erlaubt sind {setting.max_loras}.",
            )
        )

    seen: set[str] = set()
    for selected in setting.loras:
        if selected.file in seen:
            problems.append(_problem(ImageSettingErrorKind.DUPLICATE_LORA, f"Die LoRA {selected.file} ist mehrfach gewählt."))
            continue
        seen.add(selected.file)
        lora = loras_by_file.get(selected.file)
        if lora is None:
            problems.append(_problem(ImageSettingErrorKind.UNKNOWN_LORA, f"Die LoRA {selected.file} gibt es nicht im Katalog."))
            continue
        if model is not None and not _compatible(lora, model):
            problems.append(
                _problem(
                    ImageSettingErrorKind.LORA_NOT_COMPATIBLE,
                    f"Die LoRA {selected.file} passt nicht zum Modell {model.key}.",
                )
            )
        low = DEFAULT_MIN_WEIGHT if lora.min_strength is None else lora.min_strength
        high = DEFAULT_MAX_WEIGHT if lora.max_strength is None else lora.max_strength
        if not low <= selected.weight <= high:
            problems.append(
                _problem(
                    ImageSettingErrorKind.WEIGHT_OUT_OF_RANGE,
                    f"Das Gewicht {selected.weight} der LoRA {selected.file} liegt nicht zwischen {low} und {high}.",
                )
            )

        unknown = [word for word in selected.trigger_words if word not in lora.trigger_words]
        if unknown:
            problems.append(
                _problem(
                    ImageSettingErrorKind.UNKNOWN_TRIGGER_WORD,
                    f"Die LoRA {selected.file} hat die Trigger-Wörter {', '.join(unknown)} nicht.",
                )
            )

    problems.extend(_refine_problems(setting, models_by_key))
    for name, value in (
        ("Der Negativ-Prompt", setting.negative_prompt),
        ("Der Negativ-Prompt der Verfeinerung", setting.refine_negative_prompt),
    ):
        if value is not None and len(value.strip()) > MAX_NEGATIVE_PROMPT_LENGTH:
            problems.append(
                _problem(
                    ImageSettingErrorKind.INVALID_VALUE,
                    f"{name} darf höchstens {MAX_NEGATIVE_PROMPT_LENGTH} Zeichen lang sein.",
                )
            )
    return tuple(problems)


def _refine_problems(
    setting: ImageGenerationSetting, models_by_key: dict[str, ImageModelEntry]
) -> list[ImageSettingProblem]:
    problems: list[ImageSettingProblem] = []
    if setting.refine_model_key is not None:
        refine = models_by_key.get(setting.refine_model_key)
        if refine is None or not refine.is_refine_model:
            problems.append(
                _problem(
                    ImageSettingErrorKind.INVALID_REFINE,
                    f"{setting.refine_model_key} ist kein Verfeinerungsmodell des Katalogs.",
                )
            )
    elif setting.refine_enabled:
        problems.append(
            _problem(ImageSettingErrorKind.INVALID_REFINE, "Für die Verfeinerung fehlt das Modell.")
        )
    if not MIN_REFINE_STRENGTH <= setting.refine_strength <= MAX_REFINE_STRENGTH:
        problems.append(
            _problem(
                ImageSettingErrorKind.INVALID_REFINE,
                f"Die Stärke der Verfeinerung muss zwischen {MIN_REFINE_STRENGTH} und {MAX_REFINE_STRENGTH} liegen.",
            )
        )
    return problems


def _compatible(lora: ImageLoraEntry, model: ImageModelEntry) -> bool:
    """A LoRA fits when the catalog lists the model for it; a model that names a
    ``lora_kind`` additionally needs the same kind. Any model can take LoRAs once
    the catalog assigns them."""
    if model.key not in lora.model_keys:
        return False
    return model.lora_kind is None or lora.kind == model.lora_kind


def _blank_to_none(value: str | None) -> str | None:
    return (value or "").strip() or None


def _problem(kind: ImageSettingErrorKind, message: str) -> ImageSettingProblem:
    return ImageSettingProblem(kind, message)


__all__ = [
    "ImageSettingErrorKind",
    "ImageSettingProblem",
    "MAX_NEGATIVE_PROMPT_LENGTH",
    "normalize_image_generation_setting",
    "validate_image_generation_setting",
]
