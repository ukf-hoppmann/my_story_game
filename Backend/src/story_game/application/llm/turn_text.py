"""The one rendering of an earlier turn's exchange inside a model request."""

from __future__ import annotations


def exchange_text(player_input: str | None, narration: str) -> str:
    """``Spieler: …`` and ``Erzählung: …``; a turn without input has no player line."""
    narrated = f"Erzählung: {narration}"
    if player_input is None:
        return narrated
    return f"Spieler: {player_input}\n{narrated}"


__all__ = ["exchange_text"]
