"""Assemble the system prompts of the image-prompt writer in a fixed order."""

from __future__ import annotations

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


__all__ = [
    "ADDITIONS_LABEL",
    "GENRE_STYLE_LABEL",
    "RESTRICTIONS_LABEL",
    "compose_system_prompts",
]
