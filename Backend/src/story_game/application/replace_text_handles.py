"""Take the handles of a call out of the texts a proposal wants to store.

A handle only means something within one extraction call. In a text that
stays, it is replaced by the name of its entity (no model).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause
from story_game.application.llm import CandidateCondition, TurnChangeCandidate
from story_game.application.report_cleaned_items import CleanedItem
from story_game.domain import WorldEntity


@dataclass(frozen=True, slots=True)
class ReplaceTextHandlesRequest:
    candidate: TurnChangeCandidate
    entities: Mapping[str, WorldEntity]
    """The entity behind every ``e`` handle of this call."""


@dataclass(frozen=True, slots=True)
class ReplacedTexts:
    candidate: TurnChangeCandidate
    cleaned: tuple[CleanedItem, ...] = ()
    """Per changed item the handles taken out of its texts."""


class ReplaceTextHandles:
    """Replace known handles in every text to be stored.

    ``<handle>:`` at the start goes, a handle right after the name of its
    entity goes with its brackets, ``<handle>'s`` becomes the genitive of the
    name and any other handle standing alone becomes the name. Unknown handles
    stay. Fields that hold a reference (``handle``, ``source_ref``,
    ``same_as`` and so on) and the evidence quotes are not touched.
    """

    def apply(self, request: ReplaceTextHandlesRequest) -> Success[ReplacedTexts]:
        cleaned: list[CleanedItem] = []
        candidate = request.candidate
        entities = request.entities

        def area(name: str, clean_item) -> tuple:
            items = []
            for index, item in enumerate(getattr(candidate, name)):
                found: list[str] = []

                def text(value: str, found=found) -> str:
                    return _replace(value, entities, found)

                items.append(clean_item(item, text))
                if found:
                    cleaned.append(
                        CleanedItem((name, index), CleanCause.HANDLE_IN_TEXT, tuple(found))
                    )
            return tuple(items)

        def conditions(items, text):
            return tuple(CandidateCondition(text(c.name), c.lifetime) for c in items)

        result = replace(
            candidate,
            new_entities=area(
                "new_entities",
                lambda item, text: replace(
                    item,
                    label=text(item.label),
                    description=text(item.description),
                    conditions=conditions(item.conditions, text),
                    aliases=_unique(tuple(text(a) for a in item.aliases)),
                ),
            ),
            entity_updates=area(
                "entity_updates",
                lambda item, text: replace(
                    item,
                    new_conditions=conditions(item.new_conditions, text),
                    ended_conditions=tuple(text(n) for n in item.ended_conditions),
                    aliases=(
                        None
                        if item.aliases is None
                        else _unique(tuple(text(a) for a in item.aliases))
                    ),
                ),
            ),
            added_links=area(
                "added_links",
                lambda item, text: replace(item, description=text(item.description)),
            ),
            added_facts=area(
                "added_facts",
                lambda item, text: replace(item, statement=text(item.statement)),
            ),
        )
        return Success(ReplacedTexts(result, tuple(cleaned)))


_HANDLE = re.compile(r"(?<![\w-])(e\d+)(?![\w-])(['’]s(?!\w))?")


def _replace(text: str, entities: Mapping[str, WorldEntity], found: list[str]) -> str:
    """``text`` without known handles; every one taken out is added to ``found``."""
    for handle, entity in entities.items():
        if handle not in text:
            continue
        # "<handle>: …" at the start, as long as something remains.
        text, count = re.subn(rf"^\s*{re.escape(handle)}\s*:\s*(?=\S)", "", text)
        found.extend([handle] * count)
        # The name right before: the handle and its brackets go.
        names = "|".join(
            re.escape(name)
            for name in sorted((entity.label, *entity.aliases), key=len, reverse=True)
        )
        after_name = (
            rf"(?<![\w-])((?i:{names}))(?:\s*\(\s*{handle}\s*\)|\s*\[\s*{handle}\s*\]"
            rf"|\s+{handle}(?![\w-]))"
        )
        text, count = re.subn(after_name, r"\1", text)
        found.extend([handle] * count)

    def name_for(match: re.Match[str]) -> str:
        entity = entities.get(match.group(1))
        if entity is None:
            return match.group(0)
        found.append(match.group(1))
        return _genitive(entity.label) if match.group(2) else entity.label

    return _HANDLE.sub(name_for, text)


def _genitive(name: str) -> str:
    return f"{name}'" if name.casefold().endswith(("s", "ß", "x", "z")) else f"{name}s"


def _unique(names: tuple[str, ...]) -> tuple[str, ...]:
    """A replaced name can equal another one; the candidate allows each once."""
    return tuple(dict.fromkeys(name.strip() for name in names))


__all__ = ["ReplacedTexts", "ReplaceTextHandles", "ReplaceTextHandlesRequest"]
