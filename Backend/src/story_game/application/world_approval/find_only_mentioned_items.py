"""Find new items the narration only talks about (no model).

What somebody promises or plans is no thing yet. An item with a proposed
whereabouts is left alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.extraction_trace import normalize_quote
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.application.world_approval.whereabouts import (
    candidate_ends,
    fits,
    lies_on,
    placed_thing,
)
from story_game.domain import EntityKind, StableId, WorldState

_CLOSING = {"„": "“\"”", '"': '"', "“": "”", "»": "«", "«": "»"}
"""The closing marks of every opening mark of direct speech."""

_PARAGRAPH = re.compile(r"\n")


@dataclass(frozen=True, slots=True)
class FindOnlyMentionedItemsRequest:
    narration: str
    world: WorldState
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """Every usable reference and what it stands for, duplicates redirected."""
    skipped: frozenset[int] = frozenset()
    """Positions in ``new_entities`` that are left out already."""


class FindOnlyMentionedItems:
    """The positions in ``new_entities`` that only direct speech speaks of.

    The quote of the item decides when the narration holds it; else its label
    and aliases, each as a whole word. What the narration names nowhere counts
    as there.
    """

    def apply(
        self, request: FindOnlyMentionedItemsRequest
    ) -> Success[frozenset[int]]:
        if not request.narration:
            return Success(frozenset())
        text, spoken = _spoken(request.narration)
        placed = _with_whereabouts(request)
        return Success(
            frozenset(
                index
                for index, item in enumerate(request.candidate.new_entities)
                if item.kind is EntityKind.ITEM
                and index not in request.skipped
                and item.local_ref in request.entity_ids
                and request.entity_ids[item.local_ref] not in placed
                and _only_spoken(item, text, spoken)
            )
        )


def _with_whereabouts(request: FindOnlyMentionedItemsRequest) -> set[StableId]:
    """The items a usable link of the proposal places."""
    ends = candidate_ends(request.world, request.candidate, request.entity_ids)
    placed: set[StableId] = set()
    for link in request.candidate.added_links:
        source, target = ends.get(link.source_ref), ends.get(link.target_ref)
        if source is None or target is None or link.source_ref == link.target_ref:
            continue
        thing: str | None = None
        if lies_on(link.kind, source, target):
            thing = link.source_ref
        elif fits(link.kind, source, target) and link.target_ref in request.entity_ids:
            thing = placed_thing(link.kind, link.source_ref, link.target_ref)
        if thing is not None and thing in request.entity_ids:
            placed.add(request.entity_ids[thing])
    return placed


def _only_spoken(item: CandidateEntity, text: str, spoken: list[bool]) -> bool:
    quote = normalize_quote(item.evidence or "")
    found = [match.span() for match in re.finditer(re.escape(quote), text)] if quote else []
    if not found:
        found = [
            match.span()
            for name in (item.label, *item.aliases)
            if (key := normalize_quote(name))
            for match in re.finditer(rf"(?<!\w){re.escape(key)}(?!\w)", text)
        ]
    return bool(found) and all(
        spoken[position]
        for start, end in found
        for position in range(start, end)
        if text[position] != " "
    )


def _spoken(narration: str) -> tuple[str, list[bool]]:
    """``narration`` as ``normalize_quote`` shows it, and per character whether
    it is direct speech, the marks included. Speech without a closing mark ends
    with its paragraph."""
    text: list[str] = []
    spoken: list[bool] = []
    for paragraph in _PARAGRAPH.split(narration):
        closing = ""
        space = bool(text)
        for char in paragraph:
            inside = bool(closing)
            if closing and char in closing:
                closing = ""
            elif not closing and char in _CLOSING:
                closing = _CLOSING[char]
                inside = True
            if char.isspace():
                space = bool(text)
                continue
            if space:
                text.append(" ")
                spoken.append(inside)
                space = False
            for folded in char.casefold():
                text.append(folded)
                spoken.append(inside)
    return "".join(text), spoken


__all__ = ["FindOnlyMentionedItems", "FindOnlyMentionedItemsRequest"]
