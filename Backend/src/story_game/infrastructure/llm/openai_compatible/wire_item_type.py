"""What the model says a new item is, the same at game start and in a turn."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from story_game.application.llm import CandidateItemType

WireItemType = Literal["ding", "teil", "wirkung", "geste", "kulisse"] | None

ITEM_TYPE_FIELD = Field(description="What an item is; null for every other kind.")

_ITEM_TYPES = {
    "ding": CandidateItemType.THING,
    "teil": CandidateItemType.PART,
    "wirkung": CandidateItemType.EFFECT,
    "geste": CandidateItemType.GESTURE,
    "kulisse": CandidateItemType.SCENERY,
}
"""The wire words are German: the prompt names exactly these."""


def item_type_from_wire(word: WireItemType) -> CandidateItemType | None:
    return None if word is None else _ITEM_TYPES[word]


__all__ = ["ITEM_TYPE_FIELD", "WireItemType", "item_type_from_wire"]
