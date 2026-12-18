from __future__ import annotations

import pytest

from story_game.application.image_catalog import (
    ImageGenerationSetting,
    ImageLoraEntry,
    ImageModelEntry,
    ImageSettingErrorKind as Kind,
    PromptStyle,
    SelectedLora,
    validate_image_generation_setting,
)

MODELS = (
    ImageModelEntry("sdxl.modal", "SDXL", "sdxl", PromptStyle.TAGS, lora_kind="sdxl"),
    ImageModelEntry("plain.modal", "Plain", "plain", PromptStyle.SENTENCES),
    ImageModelEntry(
        "refiner.modal", "Refiner", "refiner", PromptStyle.TAGS, capabilities=("sdxl_refine",)
    ),
)
LORAS = (
    ImageLoraEntry("a.safetensors", "A", "sdxl", 0.8, ("sdxl.modal",), min_strength=0.5, max_strength=1.0),
    ImageLoraEntry("b.safetensors", "B", "sdxl", 1.0, ("sdxl.modal",), trigger_words=("cat", "hat")),
    ImageLoraEntry("other.safetensors", "O", "sdxl", 1.0, ("refiner.modal",)),
    ImageLoraEntry("flux.safetensors", "F", "flux", 1.0, ("sdxl.modal",)),
)


def problems(**fields):
    base = {"model_key": "sdxl.modal"}
    return validate_image_generation_setting(ImageGenerationSetting(**{**base, **fields}), MODELS, LORAS)


def kinds(**fields):
    return [problem.kind for problem in problems(**fields)]


def test_a_minimal_and_a_full_setting_are_valid() -> None:
    assert problems() == ()
    assert (
        problems(
            loras=(SelectedLora("a.safetensors", 1.0), SelectedLora("b.safetensors", 2.0)),
            refine_enabled=True,
            refine_model_key="refiner.modal",
            refine_strength=0.8,
            negative_prompt="x" * 2000,
        )
        == ()
    )


@pytest.mark.parametrize(
    "fields,expected",
    [
        ({"model_key": "nope.modal"}, Kind.UNKNOWN_MODEL),
        ({"loras": (SelectedLora("zzz.safetensors", 1.0),)}, Kind.UNKNOWN_LORA),
        ({"loras": (SelectedLora("flux.safetensors", 1.0),)}, Kind.LORA_NOT_COMPATIBLE),
        ({"loras": (SelectedLora("other.safetensors", 1.0),)}, Kind.LORA_NOT_COMPATIBLE),
        ({"model_key": "plain.modal", "loras": (SelectedLora("a.safetensors", 1.0),)}, Kind.LORA_NOT_COMPATIBLE),
        ({"loras": (SelectedLora("a.safetensors", 0.4),)}, Kind.WEIGHT_OUT_OF_RANGE),
        ({"loras": (SelectedLora("a.safetensors", 1.1),)}, Kind.WEIGHT_OUT_OF_RANGE),
        ({"loras": (SelectedLora("b.safetensors", 2.1),)}, Kind.WEIGHT_OUT_OF_RANGE),
        ({"loras": (SelectedLora("b.safetensors", -0.1),)}, Kind.WEIGHT_OUT_OF_RANGE),
        (
            {"loras": (SelectedLora("a.safetensors", 1.0), SelectedLora("a.safetensors", 0.9))},
            Kind.DUPLICATE_LORA,
        ),
        (
            {"max_loras": 1, "loras": (SelectedLora("a.safetensors", 1.0), SelectedLora("b.safetensors", 1.0))},
            Kind.TOO_MANY_LORAS,
        ),
        ({"loras": (SelectedLora("b.safetensors", 1.0, ("dog",)),)}, Kind.UNKNOWN_TRIGGER_WORD),
        ({"loras": (SelectedLora("a.safetensors", 1.0, ("cat",)),)}, Kind.UNKNOWN_TRIGGER_WORD),
        ({"max_loras": 0}, Kind.INVALID_MAX_LORAS),
        ({"max_loras": 11}, Kind.INVALID_MAX_LORAS),
        ({"refine_enabled": True}, Kind.INVALID_REFINE),
        ({"refine_model_key": "nope.modal"}, Kind.INVALID_REFINE),
        ({"refine_model_key": "plain.modal"}, Kind.INVALID_REFINE),
        ({"refine_strength": 0.09}, Kind.INVALID_REFINE),
        ({"refine_strength": 0.81}, Kind.INVALID_REFINE),
        ({"negative_prompt": "x" * 2001}, Kind.INVALID_VALUE),
        ({"refine_negative_prompt": "x" * 2001}, Kind.INVALID_VALUE),
    ],
)
def test_each_violation_is_reported_with_its_kind(fields, expected) -> None:
    assert expected in kinds(**fields)


def test_boundary_values_are_valid() -> None:
    assert problems(max_loras=1, loras=(SelectedLora("a.safetensors", 0.5),)) == ()
    assert problems(max_loras=10) == ()
    assert problems(refine_strength=0.1) == ()


def test_problems_name_the_offending_entry() -> None:
    (problem,) = problems(loras=(SelectedLora("zzz.safetensors", 1.0),))

    assert "zzz.safetensors" in problem.message


def test_a_model_without_a_lora_kind_takes_the_loras_the_catalog_assigns_to_it() -> None:
    assigned = (*LORAS, ImageLoraEntry("plain.safetensors", "P", "any", 1.0, ("plain.modal",)))

    result = validate_image_generation_setting(
        ImageGenerationSetting(
            model_key="plain.modal", loras=(SelectedLora("plain.safetensors", 1.0),)
        ),
        MODELS,
        assigned,
    )

    assert result == ()


def test_a_chosen_subset_of_the_trigger_words_is_valid() -> None:
    assert problems(loras=(SelectedLora("b.safetensors", 1.0, ("hat",)),)) == ()
