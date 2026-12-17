"""Loader rules for the image entries: styles, empty directives, fail-closed variants."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from story_game.application.llm import InvalidPromptPackageError
from story_game.infrastructure.llm import FilePromptPackageCatalog

SHIPPED = Path(__file__).parents[3] / "prompts" / "story.base" / "1.toml"


def load_with(tmp_path: Path, transform):  # type: ignore[no-untyped-def]
    path = tmp_path / "prompts" / "story.base" / "1.toml"
    path.parent.mkdir(parents=True)
    path.write_text(transform(SHIPPED.read_text(encoding="utf-8")), encoding="utf-8")
    return FilePromptPackageCatalog(tmp_path / "prompts").load("story.base", "1")


def test_the_shipped_package_has_styles_tags_task_and_empty_directives() -> None:
    package = FilePromptPackageCatalog(SHIPPED.parents[1]).load("story.base", "1")

    assert package.task("scene_image_prompt_tags").text
    assert package.directive("image_restrictions").text == ""
    assert package.directive("image_additions").text == ""
    assert package.directives_for("scene_image_prompt") == ()
    assert package.category("genre").option("dark_fantasy").image_style
    assert package.category("tone").option("balanced").image_style is None


def test_a_directive_may_have_an_empty_text(tmp_path: Path) -> None:
    package = load_with(tmp_path, lambda text: text)

    assert package.directive("image_additions").text == ""


@pytest.mark.parametrize(
    "transform",
    [
        lambda t: re.sub(r'image_style = "Düster[^\n]*', 'image_style = ""', t, count=1),
        lambda t: t.replace('id = "dark_fantasy"', 'unknown_field = 1\nid = "dark_fantasy"', 1),
        lambda t: t.replace('id = "scene_image_prompt_tags"', 'id = "scene_image_prompt_x"', 1),
    ],
    ids=["empty_style", "unknown_option_field", "missing_tags_task"],
)
def test_invalid_image_entries_fail_closed(tmp_path: Path, transform) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(InvalidPromptPackageError):
        load_with(tmp_path, transform)


def test_an_empty_task_text_is_still_rejected(tmp_path: Path) -> None:
    def empty_tags(text: str) -> str:
        start = text.index('id = "scene_image_prompt_tags"')
        body = text.index('text = """', start)
        end = text.index('"""\n', body + 10)
        return text[:body] + 'text = ""' + text[end + 3 :]

    with pytest.raises(InvalidPromptPackageError):
        load_with(tmp_path, empty_tags)
