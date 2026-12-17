from __future__ import annotations

from story_game.application.image_catalog import PromptStyle
from story_game.application.llm import (
    CompactImagePromptResolver,
    PromptCategory,
    PromptDirective,
    PromptOption,
    PromptPackage,
    PromptTask,
    SceneImageGenreStyleResolver,
    SceneImagePromptResolver,
)
from story_game.application.scene_image.prompt_sections import (
    ADDITIONS_LABEL,
    GENRE_STYLE_LABEL,
    RESTRICTIONS_LABEL,
    compose_system_prompts,
)
from story_game.application.llm import SceneImagePromptSelection

TASK_IDS = ("scene_image_prompt", "scene_image_prompt_tags", "scene_image_prompt_compact")


def package(restrictions: str = "", additions: str = "", style: str | None = "dunkel") -> PromptPackage:
    return PromptPackage(
        "p",
        "1",
        tuple(PromptTask(task_id, f"text {task_id}") for task_id in TASK_IDS),
        (
            PromptCategory(
                "genre",
                "dark",
                (PromptOption("dark", "d", style), PromptOption("plain", "p")),
            ),
        ),
        (
            PromptDirective("image_restrictions", restrictions, False, TASK_IDS),
            PromptDirective("image_additions", additions, False, TASK_IDS),
        ),
    )


class Catalog:
    def __init__(self, value: PromptPackage) -> None:
        self.value = value

    def load(self, package_id, version):
        return self.value


def test_the_task_follows_the_prompt_style() -> None:
    resolver = SceneImagePromptResolver(Catalog(package()))

    assert resolver.resolve("p", "1", PromptStyle.SENTENCES).task.id == "scene_image_prompt"
    assert resolver.resolve("p", "1", PromptStyle.TAGS).task.id == "scene_image_prompt_tags"


def test_directive_texts_are_read_and_empty_ones_are_none() -> None:
    filled = SceneImagePromptResolver(Catalog(package("Nur Erwachsene.", "Ein Labrador."))).resolve(
        "p", "1", PromptStyle.TAGS
    )
    empty = CompactImagePromptResolver(Catalog(package())).resolve("p", "1")

    assert (filled.restrictions, filled.additions) == ("Nur Erwachsene.", "Ein Labrador.")
    assert (empty.restrictions, empty.additions) == (None, None)
    assert empty.task.id == "scene_image_prompt_compact"


def test_the_genre_style_is_found_or_missing() -> None:
    resolver = SceneImageGenreStyleResolver(Catalog(package()))

    assert resolver.resolve("p", "1", "dark") == "dunkel"
    assert resolver.resolve("p", "1", "plain") is None
    assert resolver.resolve("p", "1", "unknown") is None


def test_system_prompts_come_in_a_fixed_order_with_labels() -> None:
    selection = SceneImagePromptSelection(PromptTask("t", "Aufgabe"), "Nur 30+", "Labrador")

    prompts = compose_system_prompts(selection, "düster", max_words=40)

    assert prompts == (
        "Aufgabe",
        f"{RESTRICTIONS_LABEL}\nNur 30+",
        f"{ADDITIONS_LABEL}\nLabrador",
        f"{GENRE_STYLE_LABEL}\ndüster",
        "Höchstens 40 Wörter.",
    )


def test_missing_parts_and_the_limit_are_left_out() -> None:
    selection = SceneImagePromptSelection(PromptTask("t", "Aufgabe"), None, None)

    assert compose_system_prompts(selection, None) == ("Aufgabe",)
    assert compose_system_prompts(selection, "x") == ("Aufgabe", f"{GENRE_STYLE_LABEL}\nx")
