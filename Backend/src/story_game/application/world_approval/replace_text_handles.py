"""Take the handles of a call out of the texts a proposal wants to store.

A handle only means something within one extraction call, and so does the local
reference of a new entity. In a text that stays, it is replaced by the name of
its entity; the handle of a link or fact has no name and goes (no model).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import CleanCause
from story_game.application.llm import (
    CandidateCondition,
    CandidateProfile,
    TurnChangeCandidate,
)
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.domain import WorldEntity

type _Names = tuple[str, ...]
"""Label first, then the aliases; empty for a handle without a name."""


@dataclass(frozen=True, slots=True)
class ReplaceTextHandlesRequest:
    candidate: TurnChangeCandidate
    entities: Mapping[str, WorldEntity]
    """The entity behind every ``e`` handle of this call."""
    nameless: frozenset[str] = frozenset()
    """The handles of links and facts of this call."""


@dataclass(frozen=True, slots=True)
class ReplacedTexts:
    candidate: TurnChangeCandidate
    cleaned: tuple[CleanedItem, ...] = ()
    """Per changed item the handles taken out of its texts."""


class ReplaceTextHandles:
    """Replace known handles in every text to be stored.

    ``<handle>:`` at the start goes, a handle next to the name of its entity
    goes with its brackets, ``<handle>'s`` becomes the genitive of the name and
    any other handle standing alone becomes the name. The local reference of a
    new entity counts as its handle when it holds a digit or an underscore, so
    that an ordinary word is never touched, and is used once. Unknown handles
    stay, and so does a required text of which nothing would be left. Fields
    that hold a reference (``handle``, ``source_ref``, ``same_as`` and so on)
    and the evidence quotes are not touched.
    """

    def apply(self, request: ReplaceTextHandlesRequest) -> Success[ReplacedTexts]:
        cleaned: list[CleanedItem] = []
        candidate = request.candidate
        texts = _Replacer(*_handles(request))

        def area(name: str, clean_item) -> tuple:
            items = []
            for index, item in enumerate(getattr(candidate, name)):
                found: list[str] = []
                items.append(clean_item(item, _Item(texts, found)))
                if found:
                    cleaned.append(
                        CleanedItem((name, index), CleanCause.HANDLE_IN_TEXT, tuple(found))
                    )
            return tuple(items)

        result = replace(
            candidate,
            new_entities=area(
                "new_entities",
                lambda item, clean: replace(
                    item,
                    label=(label := clean.required(item.label)),
                    description=clean.optional(item.description),
                    conditions=clean.conditions(item.conditions),
                    aliases=clean.aliases(item.aliases, label),
                    profile=clean.profile(item.profile),
                ),
            ),
            entity_updates=area(
                "entity_updates",
                lambda item, clean: replace(
                    item,
                    new_name=clean.optional(item.new_name),
                    new_conditions=clean.conditions(item.new_conditions),
                    ended_conditions=tuple(map(clean.required, item.ended_conditions)),
                    aliases=(
                        None if item.aliases is None else clean.aliases(item.aliases)
                    ),
                    profile=clean.profile(item.profile),
                ),
            ),
            added_links=area(
                "added_links",
                lambda item, clean: replace(
                    item, description=clean.optional(item.description)
                ),
            ),
            added_facts=area(
                "added_facts",
                lambda item, clean: replace(item, statement=clean.required(item.statement)),
            ),
        )
        return Success(ReplacedTexts(result, tuple(cleaned)))


def _handles(
    request: ReplaceTextHandlesRequest,
) -> tuple[dict[str, _Names], dict[str, _Names]]:
    """The names behind the handles and, by case-folded spelling, behind the
    local references. A reference spelled like the handle of a link or fact
    means the new entity, because only that can be a subject."""
    handles: dict[str, _Names] = {
        handle: (entity.label, *entity.aliases)
        for handle, entity in request.entities.items()
    }
    new = request.candidate.new_entities
    uses = Counter(item.local_ref.casefold() for item in new)
    wanted = {
        item.local_ref.casefold(): item
        for item in new
        if uses[item.local_ref.casefold()] == 1
        and item.local_ref not in handles
        and re.search(r"[\d_]", item.local_ref)
    }
    handles |= {
        handle: () for handle in request.nameless if handle.casefold() not in wanted
    }
    # A label may hold handles itself; it stands for its reference without them.
    first, all_references = _Replacer(handles, {}), _Replacer({}, dict.fromkeys(wanted, ()))
    references: dict[str, _Names] = {}
    for reference, item in wanted.items():
        label = first.apply(item.label, []) or item.label
        if not all_references.holds_one(label):
            references[reference] = (label, *item.aliases)
    return handles, references


class _Replacer:
    """Replace the handles of one call in a text."""

    def __init__(
        self, handles: Mapping[str, _Names], references: Mapping[str, _Names]
    ) -> None:
        self._handles = handles
        self._references = references
        spellings = [re.escape(h) for h in sorted(handles, key=len, reverse=True)]
        spellings += [
            f"(?i:{re.escape(r)})" for r in sorted(references, key=len, reverse=True)
        ]
        one = rf"(?<![\w-])(?:{'|'.join(spellings) or '(?!)'})(?![\w-])"
        self._one = re.compile(one)
        self._at_start = re.compile(rf"^\s*({one})\s*:\s*(?=\S)")
        self._before_name = re.compile(rf"({one})\s*[(\[]\s*([^()\[\]]+?)\s*[)\]]")
        self._in_brackets = re.compile(
            rf"(\s*)([(\[])\s*({one}(?:\s*[,;/]\s*{one})*)\s*([)\]])"
        )
        self._alone = re.compile(rf"(\s*)({one})(['’]s(?!\w))?")

    def holds_one(self, text: str) -> bool:
        return self._one.search(text) is not None

    def apply(self, text: str, found: list[str]) -> str:
        """``text`` without handles, perhaps empty; what goes is added to ``found``."""
        if not self.holds_one(text):
            return text
        gaps: list[str] = []

        def at_start(match: re.Match[str]) -> str:
            found.append(match[1])
            return ""

        def before_name(match: re.Match[str]) -> str:
            if not _is_name(match[2], self._names(match[1])):
                return match[0]
            found.append(match[1])
            return match[2]

        def in_brackets(match: re.Match[str]) -> str:
            before = match.string[: match.start()]
            kept: list[str] = []
            for handle in self._one.findall(match[3]):
                found.append(handle)
                names = self._names(handle)
                if names and not _ends_with_name(before, names):
                    kept.append(names[0])
            if kept:
                return f"{match[1]}{match[2]}{', '.join(dict.fromkeys(kept))}{match[4]}"
            gaps.append(match[3])
            return ""

        def alone(match: re.Match[str]) -> str:
            names = self._names(match[2])
            found.append(match[2])
            if not names:
                gaps.append(match[2])
                return ""
            if match[1] and _ends_with_name(match.string[: match.start()], names):
                return _ending(names[0]) if match[3] else ""
            return match[1] + names[0] + (_ending(names[0]) if match[3] else "")

        text = self._at_start.sub(at_start, text)
        text = self._before_name.sub(before_name, text)
        text = self._in_brackets.sub(in_brackets, text)
        text = self._alone.sub(alone, text)
        if gaps:
            text = re.sub(r"^[\s,;:]+", "", text)
        return text if any(char.isalnum() for char in text) else ""

    def _names(self, handle: str) -> _Names:
        if handle in self._handles:
            return self._handles[handle]
        return self._references[handle.casefold()]


class _Item:
    """Clean the texts of one proposal item and collect what was found."""

    def __init__(self, texts: _Replacer, found: list[str]) -> None:
        self._texts = texts
        self._found = found

    def optional(self, text: str) -> str:
        return self._texts.apply(text, self._found)

    def required(self, text: str) -> str:
        found: list[str] = []
        cleaned = self._texts.apply(text, found)
        if not cleaned or cleaned == text:
            return text
        self._found.extend(found)
        return cleaned

    def conditions(
        self, conditions: tuple[CandidateCondition, ...]
    ) -> tuple[CandidateCondition, ...]:
        return tuple(CandidateCondition(self.required(c.name), c.lifetime) for c in conditions)

    def profile(self, profile: CandidateProfile | None) -> CandidateProfile | None:
        if profile is None:
            return None
        return replace(
            profile,
            age=self.optional(profile.age),
            appearance=self.optional(profile.appearance),
            background=self.optional(profile.background),
            traits=self.optional(profile.traits),
            abilities=self.optional(profile.abilities),
        )

    def aliases(self, aliases: _Names, label: str = "") -> _Names:
        """A replaced name can equal the label or another alias; each counts once."""
        cleaned = [(alias, self.optional(alias).strip()) for alias in aliases]
        return tuple(
            dict.fromkeys(
                name
                for alias, name in cleaned
                if name and (name == alias or name.casefold() != label.casefold())
            )
        )


def _is_name(text: str, names: _Names) -> bool:
    return text.casefold() in {name.casefold() for name in names}


def _ends_with_name(text: str, names: _Names) -> bool:
    return any(
        re.search(rf"(?<![\w-]){re.escape(name)}\s*$", text, re.IGNORECASE)
        for name in names
    )


def _ending(name: str) -> str:
    return "'" if name.casefold().endswith(("s", "ß", "x", "z")) else "s"


__all__ = ["ReplacedTexts", "ReplaceTextHandles", "ReplaceTextHandlesRequest"]
