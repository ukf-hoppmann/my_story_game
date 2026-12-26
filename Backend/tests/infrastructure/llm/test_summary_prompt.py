"""One summary instruction for the default package and every shipped prompt set."""

from __future__ import annotations

from pathlib import Path

from story_game.infrastructure.llm import FilePromptPackageCatalog, FilePromptSetCatalog

PROMPT_ROOT = Path(__file__).parents[3] / "prompts"
PACKAGE, VERSION = "story.base", "1"


def _texts() -> dict[str, str]:
    sets = FilePromptSetCatalog(PROMPT_ROOT)
    packages = {"default": FilePromptPackageCatalog(PROMPT_ROOT).load(PACKAGE, VERSION)}
    for reference in sets.references():
        packages[reference.label] = sets.load_set(PACKAGE, VERSION, reference.label)
    return {label: package.task("story_summary").text for label, package in packages.items()}


def test_every_prompt_set_carries_the_same_summary_instruction() -> None:
    texts = _texts()

    assert len(texts) >= 6
    assert set(texts.values()) == {texts["default"]}


def test_the_instruction_asks_for_one_new_paragraph_of_prose() -> None:
    text = _texts()["default"]

    assert "Absatz wird an die früheren Zusammenfassungen angehängt" in text
    assert "Schreibe zusammenhängende Prosa" in text
    assert "bisherige Zusammenfassung" not in text
