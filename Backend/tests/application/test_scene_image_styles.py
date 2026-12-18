"""Image generation per prompt style: sequence, system prompts, trigger words, render request."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.image_catalog import (
    ImageGenerationSetting,
    PromptStyle,
    SelectedLora,
)
from story_game.application.llm import PromptDirective, SceneImagePromptText
from story_game.application.scene_image.prompt_sections import (
    ADDITIONS_LABEL,
    GENRE_STYLE_LABEL,
    RESTRICTIONS_LABEL,
    apply_trigger_words,
    limit_words,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application.test_scene_image import (
    CATALOG,
    NOW,
    PROMPT_ROOT,
    FakeCompactor,
    FakePromptWriter,
    FakeRenderer,
    FixedConfigurationResolver,
    build_generate,
    job_for,
)

TAG_SETTING = ImageGenerationSetting(
    "sdxl.modal",
    loras=(SelectedLora("cat.safetensors", 1.5), SelectedLora("hat.safetensors", 0.9)),
    negative_prompt="blurry",
)
SENTENCE_SETTING = ImageGenerationSetting("flat.modal")


class FilledDirectives:
    """The shipped package with the admin's directives filled in."""

    def __init__(self, restrictions: str = "", additions: str = "") -> None:
        self._inner = FilePromptPackageCatalog(PROMPT_ROOT)
        self._texts = {"image_restrictions": restrictions, "image_additions": additions}

    def load(self, package_id, version):
        package = self._inner.load(package_id, version)
        directives = tuple(
            replace(d, text=self._texts.get(d.id, d.text)) for d in package.directives
        )
        return replace(package, directives=directives)


def run(job, store, catalog=None, *, writer=None, compactor=None, renderer=None):
    writer = writer or FakePromptWriter(Success(SceneImagePromptText("a b c d e f g h")))
    compactor = compactor or FakeCompactor(Success(SceneImagePromptText("short one")))
    renderer = renderer or FakeRenderer()
    operation = build_generate(
        catalog or FilledDirectives(),
        store,
        FixedConfigurationResolver(),
        writer,
        compactor,
        renderer,
        NOW,
    )
    result = operation.apply(job)
    assert isinstance(result, Success), result
    return writer, compactor, renderer


def test_sentences_without_refine_make_one_prompt_call_and_no_refinement() -> None:
    job, store = job_for(SENTENCE_SETTING, CATALOG)

    writer, compactor, renderer = run(job, store)

    assert compactor.call is None
    assert renderer.request.refinement is None
    assert renderer.request.prompt == "a b c d e f g h"
    assert "scene_image_prompt_tags" not in writer.call.request.system_prompts[0]
    assert "Höchstens" not in "".join(writer.call.request.system_prompts)


def test_sentences_with_refine_add_a_compact_prompt_call() -> None:
    setting = ImageGenerationSetting(
        "flat.modal", refine_enabled=True, refine_model_key="refiner.modal", refine_strength=0.4
    )
    job, store = job_for(setting, CATALOG)

    writer, compactor, renderer = run(job, store)

    assert compactor.call.request.prompt == "a b c d e f g h"
    assert compactor.call.request.max_words == 5
    refinement = renderer.request.refinement
    assert (refinement.prompt, refinement.model, refinement.strength) == (
        "short one",
        "refiner-adapter",
        0.4,
    )


def test_tags_make_one_call_with_a_word_limit_and_cut_the_result() -> None:
    job, store = job_for(TAG_SETTING, CATALOG)

    writer, compactor, renderer = run(job, store)

    assert compactor.call is None
    assert writer.call.request.system_prompts[-1] == "Höchstens 5 Wörter."
    assert "Bildbegriffe" in writer.call.request.system_prompts[0]
    # five words of the model's answer, trigger words of both LoRAs in front
    assert renderer.request.prompt == "fancyhat, cat, a b c d e"
    assert store.saved_prompts[job.record.image_id][0] == "fancyhat, cat, a b c d e"


def test_tags_with_refine_reuse_the_prompt_with_the_trigger_words() -> None:
    setting = replace(
        TAG_SETTING, refine_enabled=True, refine_model_key="refiner.modal", refine_negative_prompt="ugly"
    )
    job, store = job_for(setting, CATALOG)

    _, compactor, renderer = run(job, store)

    assert compactor.call is None
    assert renderer.request.refinement.prompt == "fancyhat, cat, a b c d e"
    assert renderer.request.refinement.negative_prompt == "ugly"
    assert store.saved_prompts[job.record.image_id][1] == "fancyhat, cat, a b c d e"


def test_the_render_request_carries_loras_and_the_negative_prompt() -> None:
    job, store = job_for(TAG_SETTING, CATALOG)

    _, _, renderer = run(job, store)

    assert [(l.file, l.weight) for l in renderer.request.loras] == [
        ("cat.safetensors", 1.5),
        ("hat.safetensors", 0.9),
    ]
    assert renderer.request.negative_prompt == "blurry"
    assert renderer.request.model == "sdxl-adapter"


def test_system_prompts_hold_restrictions_additions_and_genre_style_in_order() -> None:
    job, store = job_for(TAG_SETTING, CATALOG)

    writer, _, _ = run(
        job, store, FilledDirectives("Nur Personen über 30.", "Ein Labrador.")
    )

    prompts = writer.call.request.system_prompts
    assert prompts[1] == f"{RESTRICTIONS_LABEL}\nNur Personen über 30."
    assert prompts[2] == f"{ADDITIONS_LABEL}\nEin Labrador."
    assert prompts[3].startswith(f"{GENRE_STYLE_LABEL}\n")
    assert prompts[-1] == "Höchstens 5 Wörter."


def test_restrictions_also_reach_the_compact_prompt_writer() -> None:
    setting = ImageGenerationSetting(
        "flat.modal", refine_enabled=True, refine_model_key="refiner.modal"
    )
    job, store = job_for(setting, CATALOG)

    _, compactor, _ = run(job, store, FilledDirectives("Nur Personen über 30."))

    assert f"{RESTRICTIONS_LABEL}\nNur Personen über 30." in compactor.call.request.system_prompts
    assert compactor.call.request.system_prompts[-1] == "Höchstens 5 Wörter."


@pytest.mark.parametrize(
    "prompt,style,words,expected",
    [
        ("a dog", PromptStyle.TAGS, ["x", "y"], "x, y, a dog"),
        ("A dog.", PromptStyle.SENTENCES, ["x", "y"], "x, y. A dog."),
        ("a dog", PromptStyle.TAGS, ["x", "X", " x "], "x, a dog"),
        ("a dog wearing fancyhat", PromptStyle.TAGS, ["fancyhat", "cat"], "cat, a dog wearing fancyhat"),
        ("a dog", PromptStyle.TAGS, [], "a dog"),
        ("a dog", PromptStyle.SENTENCES, ["", "  "], "a dog"),
    ],
)
def test_trigger_words_keep_order_skip_repeats_and_existing_words(prompt, style, words, expected) -> None:
    assert apply_trigger_words(prompt, style, words) == expected


def test_limit_words_cuts_to_the_maximum() -> None:
    assert limit_words("a b  c d", 3) == "a b c"
    assert limit_words("a b", 5) == "a b"
