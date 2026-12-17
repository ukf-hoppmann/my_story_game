from __future__ import annotations

import pytest

from story_game.application.contracts import Failure, Success
from story_game.application.image_catalog import (
    ImageCatalogErrorKind,
    PromptStyle,
    SkippedEntryKind,
)
from story_game.infrastructure.configuration.image_catalog import TomlImageCatalogParser

BASE = """
[settings]
max_loras = 6

[template."tag-model.modal"]
name = "Tag Model"
kind = "t2i"
adapter = "modal"
adapter_name = "tag-model"
prompt_style = "style.sdxl"
defaults = { steps = 30, guidance = 5.0 }
capabilities = { img2img = "", sdxl_refine = "" }
lora_kind = "sdxl"

[template."sentence-model.modal"]
name = "Sentence Model"
kind = "t2i"
adapter = "modal"
adapter_name = "sentence-model"
prompt_style = "style.qwen-image"
lora_kind = "none"

[template."video-model.modal"]
name = "Video"
kind = "t2v"
adapter = "modal"
adapter_name = "video-model"
prompt_style = "style.sdxl"

[template."local-model.local"]
name = "Local"
kind = "t2i"
adapter = "comfy"
adapter_name = "local-model"
prompt_style = "style.sdxl"

[template."odd-model.modal"]
name = "Odd"
kind = "t2i"
adapter = "modal"
adapter_name = "odd"
prompt_style = "style.unknown"

[lora."fancy_hat.safetensors"]
label = "Fancy hat"
group = "Clothes"
kind = "sdxl"
strength = 0.8
min_strength = 0.5
max_strength = 1.0
trigger_words = [" fancyhat ", "FancyHat", "hat"]
sensitive = true
models = ["tag-model.modal", "video-model.modal"]
description = "A hat."
assistant_notes = "Use for hats."
source_name = "Fancy Hat v2"
unknown_extra_field = 1

[lora."orphan.safetensors"]
label = "Orphan"
kind = "sdxl"
strength = 1.0
models = ["video-model.modal"]

[lora."clip.safetensors"]
label = "Clip"
kind = "wan"
strength = 1.0
models = ["tag-model.modal"]
partner_file = "clip_low.safetensors"

[unknown_table]
anything = true
"""


def parse(text: str):
    return TomlImageCatalogParser().parse(text)


def replaced(old: str, new: str) -> str:
    assert old in BASE
    return BASE.replace(old, new, 1)


def test_models_and_loras_are_imported_in_file_order() -> None:
    result = parse(BASE)

    assert isinstance(result, Success), result
    models = {model.key: model for model in result.data.models}
    assert list(models) == ["tag-model.modal", "sentence-model.modal"]
    tag = models["tag-model.modal"]
    assert (tag.name, tag.adapter_name, tag.prompt_style) == (
        "Tag Model",
        "tag-model",
        PromptStyle.TAGS,
    )
    assert (tag.lora_kind, tag.steps, tag.guidance) == ("sdxl", 30, 5.0)
    assert tag.capabilities == ("img2img", "sdxl_refine")
    assert tag.is_refine_model
    sentence = models["sentence-model.modal"]
    assert sentence.prompt_style is PromptStyle.SENTENCES
    assert sentence.lora_kind is None
    assert (sentence.steps, sentence.guidance) == (None, None)


def test_a_lora_keeps_only_imported_models_and_normalizes_trigger_words() -> None:
    result = parse(BASE)

    (lora,) = result.data.loras
    assert lora.file == "fancy_hat.safetensors"
    assert lora.model_keys == ("tag-model.modal",)
    assert lora.trigger_words == ("fancyhat", "hat")
    assert (lora.label, lora.group, lora.kind, lora.strength) == ("Fancy hat", "Clothes", "sdxl", 0.8)
    assert (lora.min_strength, lora.max_strength) == (0.5, 1.0)
    assert lora.sensitive is True
    assert (lora.description, lora.assistant_notes, lora.source_name) == (
        "A hat.",
        "Use for hats.",
        "Fancy Hat v2",
    )


def test_unused_entries_are_skipped_with_a_reason() -> None:
    skipped = {(s.kind, s.key): s.reason for s in parse(BASE).data.skipped}

    assert "t2v" in skipped[(SkippedEntryKind.MODEL, "video-model.modal")]
    assert "comfy" in skipped[(SkippedEntryKind.MODEL, "local-model.local")]
    assert "style.unknown" in skipped[(SkippedEntryKind.MODEL, "odd-model.modal")]
    assert "kein importiertes Bildmodell" in skipped[(SkippedEntryKind.LORA, "orphan.safetensors")]
    assert (SkippedEntryKind.LORA, "clip.safetensors") in skipped


@pytest.mark.parametrize(
    "text",
    [
        "not = [valid",
        '[lora."../evil.safetensors"]\nlabel="x"\nkind="sdxl"\nstrength=1.0\nmodels=["tag-model.modal"]',
        '[lora."noext.bin"]\nlabel="x"\nkind="sdxl"\nstrength=1.0\nmodels=["tag-model.modal"]',
    ],
)
def test_broken_documents_fail_closed(text: str) -> None:
    result = parse(BASE + "\n" + text if "tag-model" in text else text)

    assert isinstance(result, Failure)
    assert result.error.kind is ImageCatalogErrorKind.INVALID_DOCUMENT


@pytest.mark.parametrize(
    "old,new",
    [
        ("min_strength = 0.5", "min_strength = 0.9"),  # min above strength
        ("max_strength = 1.0", "max_strength = 3.0"),  # outside -2..2
        ('label = "Fancy hat"', 'label = " "'),
        ('trigger_words = [" fancyhat ", "FancyHat", "hat"]', 'trigger_words = ["a", ""]'),
        ("max_loras = 6", "max_loras = 11"),
    ],
)
def test_invalid_values_name_the_entry(old: str, new: str) -> None:
    result = parse(replaced(old, new))

    assert isinstance(result, Failure)
    assert result.error.kind is ImageCatalogErrorKind.INVALID_DOCUMENT
    assert result.error.message


def test_the_shipped_example_catalog_is_read_by_the_parser() -> None:
    from pathlib import Path

    example = Path(__file__).resolve().parents[3] / "configs" / "image-catalog.example.toml"

    result = parse(example.read_text(encoding="utf-8"))

    assert isinstance(result, Success)
    data = result.data
    styles = {model.key: model.prompt_style for model in data.models}
    assert styles == {
        "example-sdxl.modal": PromptStyle.TAGS,
        "example-sentences.modal": PromptStyle.SENTENCES,
    }
    assert [model.key for model in data.models if model.is_refine_model] == ["example-sdxl.modal"]
    assert {lora.file for lora in data.loras} == {
        "example_lighting.safetensors",
        "example_paper.safetensors",
    }
    assert data.skipped == ()
