"""Render a character's profile for a model."""

from __future__ import annotations

from story_game.domain import CharacterProfile

_LABELS = {
    "age": "Alter",
    "gender": "Geschlecht",
    "appearance": "Aussehen",
    "background": "Hintergrund",
    "traits": "Eigenschaften",
    "abilities": "Fähigkeiten",
}


def profile_text(profile: CharacterProfile) -> str:
    """The filled fields as ``Steckbrief: Alter: …; …``; empty without any."""
    filled = profile.filled()
    if not filled:
        return ""
    return "Steckbrief: " + "; ".join(
        f"{_LABELS[name]}: {text}" for name, text in filled.items()
    )


__all__ = ["profile_text"]
