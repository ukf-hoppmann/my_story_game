"""Assemble the system prompts of the image-prompt writer in a fixed order."""

from __future__ import annotations

from collections.abc import Iterable

from story_game.application.image_catalog import PromptStyle
from story_game.application.llm import SceneImagePromptSelection

RESTRICTIONS_LABEL = "Verbindliche Einschränkungen für das Bild (haben Vorrang vor allem anderen):"
ADDITIONS_LABEL = "Zusätzliche Wünsche für jedes Bild (soweit sie zur Szene passen):"
GENRE_STYLE_LABEL = "Bildstil des Genres:"


def compose_system_prompts(
    selection: SceneImagePromptSelection,
    genre_style: str | None,
    *,
    max_words: int | None = None,
) -> tuple[str, ...]:
    """Task text, restrictions, additions, genre style, then the word limit.

    Parts that are absent or empty are left out; the task text is always first.
    """
    prompts = [selection.task.text]
    if selection.restrictions:
        prompts.append(f"{RESTRICTIONS_LABEL}\n{selection.restrictions}")
    if selection.additions:
        prompts.append(f"{ADDITIONS_LABEL}\n{selection.additions}")
    if genre_style:
        prompts.append(f"{GENRE_STYLE_LABEL}\n{genre_style}")
    if max_words is not None:
        prompts.append(f"Höchstens {max_words} Wörter.")
    return tuple(prompts)


def apply_trigger_words(
    prompt: str, style: PromptStyle, trigger_words: Iterable[str]
) -> str:
    """Put the trigger words of the chosen LoRAs in front of the main prompt.

    Words keep the LoRA order, repeats (any letter case) are dropped, and words
    the prompt already contains are not added again. Tags get a comma list
    ("w1, w2, prompt"), sentences a lead-in sentence ("w1, w2. prompt").
    """
    lowered = prompt.casefold()
    seen: set[str] = set()
    words: list[str] = []
    for word in trigger_words:
        key = word.strip().casefold()
        if not key or key in seen or key in lowered:
            continue
        seen.add(key)
        words.append(word.strip())
    if not words:
        return prompt
    separator = ", " if style is PromptStyle.TAGS else ". "
    return f"{', '.join(words)}{separator}{prompt}"


def limit_words(text: str, max_words: int) -> str:
    """Cut ``text`` to at most ``max_words`` whitespace-separated words."""
    return " ".join(text.split()[:max_words])


__all__ = [
    "apply_trigger_words",
    "limit_words",
    "ADDITIONS_LABEL",
    "GENRE_STYLE_LABEL",
    "RESTRICTIONS_LABEL",
    "compose_system_prompts",
]
