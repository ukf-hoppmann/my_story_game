"""Titel über den Bausteinen eines protokollierten Prompts."""
from __future__ import annotations

from pathlib import Path

from tools.content_log_prompts import PromptBlocks, system_segments, user_segments

PACKAGE = '''
[[tasks]]
id = "story_generation"
text = """
Erzeuge den nächsten Abschnitt.

Halte dich an die Welt.
"""

[[categories]]
id = "extraction"
[[categories.options]]
id = "combined"
description = "Extrahiere nur belegte Änderungen."

[[directives]]
id = "dialog"
text = "Gib Gespräche als wörtliche Rede wieder."
'''


def blocks(tmp_path: Path) -> list[tuple[str, str]]:
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "1.toml").write_text(PACKAGE, encoding="utf-8")
    return PromptBlocks(tmp_path).load()


def titles(segments: list[dict[str, str]]) -> list[str]:
    return [s["title"] for s in segments]


def test_system_prompt_is_titled_by_block_and_keeps_its_text(tmp_path: Path) -> None:
    text = ("Erzeuge den nächsten Abschnitt.\n\nHalte dich an die Welt.\n\n"
            "Im Admin geändert.\n\nGib Gespräche als wörtliche Rede wieder.\n\n"
            "Extrahiere nur belegte Änderungen.")
    segments = system_segments(text, blocks(tmp_path))
    assert titles(segments) == [
        "Aufgabe: story_generation", "nicht zugeordnet", "Direktive: dialog", "Option: extraction / combined"]
    assert "".join(s["text"] for s in segments) == text


def test_missing_prompt_folder_leaves_the_text_unassigned(tmp_path: Path) -> None:
    assert titles(system_segments("Hallo", PromptBlocks(tmp_path / "fehlt").load())) == ["nicht zugeordnet"]


def test_user_prompt_is_titled_by_its_section_markers() -> None:
    text = "[configuration]\nSprache: de\n\n[turn 1]\nA [x] B\n\n[user_prompt]\nLos"
    segments = user_segments(text)
    assert titles(segments) == ["configuration", "turn 1", "user_prompt"]
    assert "".join(s["text"] for s in segments) == text
