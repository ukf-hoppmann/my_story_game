"""Compare short texts without case and punctuation."""

from __future__ import annotations

import unicodedata


def comparison_key(text: str) -> str:
    """The form under which two texts are equal; a text of punctuation stays."""
    words = "".join(
        " " if unicodedata.category(char).startswith("P") else char
        for char in text.casefold()
    )
    return " ".join(words.split()) or text.strip().casefold()


__all__ = ["comparison_key"]
