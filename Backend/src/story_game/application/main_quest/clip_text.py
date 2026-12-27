"""Cut a model text to the length the user may start a main quest with."""

from __future__ import annotations

_ELLIPSIS = "…"


def clip_at_word(text: str, limit: int) -> str:
    """``text`` unchanged, or cut after a whole word and ending with ``…``.

    A single word longer than the limit is cut inside.
    """
    if len(text) <= limit:
        return text
    cut = text[: limit - len(_ELLIPSIS)]
    if not text[len(cut)].isspace():
        words = cut.rsplit(maxsplit=1)
        cut = words[0] if len(words) == 2 else cut
    return cut.rstrip() + _ELLIPSIS


__all__ = ["clip_at_word"]
