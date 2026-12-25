"""Keep the handles of one call out of the text a proposal would store.

The extraction addresses existing objects by short handles and new ones by
local references, and now and then writes one into a name or a statement. This
step runs before every other check: a handle with a name is replaced by it, one
without a name (link, fact) is removed, and a handle in brackets goes with its
brackets. A local reference counts only when it holds a digit or an underscore,
so that an ordinary word is never touched. References, evidence and ended
conditions stay as they are. No model is involved and nothing is written.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.extraction_trace import normalize_name
from story_game.application.llm import CandidateCondition, TurnChangeCandidate
from story_game.domain import InvariantCode, StableId, WorldState


@dataclass(frozen=True, slots=True)
class ReplaceHandlesInTextRequest:
    """The world, the candidate and the handles this call handed out."""

    world: WorldState
    candidate: TurnChangeCandidate
    entity_handles: Mapping[str, StableId]
    link_handles: Mapping[str, StableId]
    fact_handles: Mapping[str, StableId]


@dataclass(frozen=True, slots=True)
class TrimmedHandles:
    """The handles taken out of the text of one proposal item."""

    area: str
    index: int
    code: InvariantCode
    names: tuple[str, ...] = field(repr=False)
    """The handles as written; for the content log only."""


@dataclass(frozen=True, slots=True)
class ReplacedHandles:
    candidate: TurnChangeCandidate
    trimmed: tuple[TrimmedHandles, ...] = ()


class ReplaceHandlesInText:
    """Replace handles by names in every text a proposal wants to store.

    A required text that would be empty keeps its original wording, so that the
    item can still be built. An alias that is nothing but handles is removed, as
    is one that would repeat another alias or the label after the replacement.
    """

    def apply(self, request: ReplaceHandlesInTextRequest) -> Success[ReplacedHandles]:
        handles = _Handles.of(request)
        candidate = request.candidate
        trimmed: list[TrimmedHandles] = []
        if handles is None:
            return Success(ReplacedHandles(candidate))
        labels = {entity.id: entity.label for entity in request.world.entities}

        def note(area: str, index: int, found: list[str]) -> None:
            if found:
                trimmed.append(
                    TrimmedHandles(area, index, InvariantCode.HANDLE_IN_TEXT, tuple(found))
                )

        new_entities = []
        for index, item in enumerate(candidate.new_entities):
            found: list[str] = []
            label = handles.required(item.label, found)
            new_entities.append(
                replace(
                    item,
                    label=label,
                    description=handles.optional(item.description, found),
                    aliases=handles.aliases(item.aliases, label, found),
                    conditions=handles.conditions(item.conditions, found),
                )
            )
            note("new_entities", index, found)

        updates = []
        for index, item in enumerate(candidate.entity_updates):
            found = []
            label = labels.get(request.entity_handles.get(item.handle), "")
            updates.append(
                replace(
                    item,
                    added_conditions=handles.conditions(item.added_conditions, found),
                    aliases=(
                        None
                        if item.aliases is None
                        else handles.aliases(item.aliases, label, found)
                    ),
                )
            )
            note("entity_updates", index, found)

        links = []
        for index, item in enumerate(candidate.added_links):
            found = []
            links.append(replace(item, description=handles.optional(item.description, found)))
            note("added_links", index, found)

        facts = []
        for index, item in enumerate(candidate.added_facts):
            found = []
            facts.append(replace(item, statement=handles.required(item.statement, found)))
            note("added_facts", index, found)

        return Success(
            ReplacedHandles(
                replace(
                    candidate,
                    new_entities=tuple(new_entities),
                    entity_updates=tuple(updates),
                    added_links=tuple(links),
                    added_facts=tuple(facts),
                ),
                tuple(trimmed),
            )
        )


class _Handles:
    """Find the handles of one call and replace them in a text."""

    def __init__(
        self, names: Mapping[str, str | None], references: Mapping[str, str | None]
    ) -> None:
        self._names = names
        """Register handles by their exact spelling."""
        self._references = references
        """Local references by their case-folded spelling."""
        alternatives = [re.escape(key) for key in sorted(names, key=len, reverse=True)]
        alternatives += [
            f"(?i:{re.escape(key)})" for key in sorted(references, key=len, reverse=True)
        ]
        token = f"(?<![\\w-])(?:{'|'.join(alternatives)})(?![\\w-])"
        self._token = re.compile(token)
        self._bracketed = re.compile(
            rf"[(\[]\s*{token}(?:\s*[,;/]\s*{token})*\s*[)\]]"
        )

    @classmethod
    def of(cls, request: ReplaceHandlesInTextRequest) -> "_Handles | None":
        """The handles of the call, or ``None`` if there are none."""
        labels = {entity.id: entity.label for entity in request.world.entities}
        names: dict[str, str | None] = {
            handle: labels[entity_id]
            for handle, entity_id in request.entity_handles.items()
            if entity_id in labels
        }
        for handle in (*request.link_handles, *request.fact_handles):
            names[handle] = None
        items = request.candidate.new_entities
        proposed = [item.local_ref.casefold() for item in items]
        wanted = {
            item.local_ref.casefold(): item.label
            for item in items
            if proposed.count(item.local_ref.casefold()) == 1
            and item.local_ref not in names
            and any(char.isdigit() or char == "_" for char in item.local_ref)
        }
        if not names and not wanted:
            return None
        # A label may itself hold handles; it names its reference without them.
        register = cls(names, {}) if names else None
        every = cls(names, dict.fromkeys(wanted))
        references: dict[str, str | None] = {}
        for reference, label in wanted.items():
            name = register.optional(label, []) if register else label
            if name and not every._token.search(name):
                references[reference] = name
        if not names and not references:
            return None
        return cls(names, references)

    def optional(self, text: str, found: list[str]) -> str:
        """``text`` without handles; adds what was found to ``found``."""
        hits = self._token.findall(text)
        if not hits:
            return text
        found.extend(hits)
        cleaned = self._bracketed.sub("", text)
        cleaned = self._token.sub(lambda match: self._name(match.group()) or "", cleaned)
        return _tidy(cleaned)

    def required(self, text: str, found: list[str]) -> str:
        """Like ``optional``, but the original stays if nothing would be left."""
        hits: list[str] = []
        cleaned = self.optional(text, hits)
        if not cleaned:
            return text
        found.extend(hits)
        return cleaned

    def aliases(
        self, aliases: tuple[str, ...], label: str, found: list[str]
    ) -> tuple[str, ...]:
        cleaned: list[tuple[str, bool]] = []
        for alias in aliases:
            hits = self._token.findall(alias)
            if not hits:
                cleaned.append((alias, False))
                continue
            found.extend(hits)
            if _tidy(self._token.sub("", self._bracketed.sub("", alias))):
                cleaned.append((self.optional(alias, []), True))
        taken = {normalize_name(alias) for alias, changed in cleaned if not changed}
        taken.add(normalize_name(label))
        kept: list[str] = []
        for alias, changed in cleaned:
            if changed:
                if normalize_name(alias) in taken:
                    continue
                taken.add(normalize_name(alias))
            kept.append(alias)
        return tuple(kept)

    def conditions(
        self, conditions: tuple[CandidateCondition, ...], found: list[str]
    ) -> tuple[CandidateCondition, ...]:
        return tuple(
            replace(
                item,
                name=self.required(item.name, found),
                description=self.optional(item.description, found),
            )
            for item in conditions
        )

    def _name(self, token: str) -> str | None:
        if token in self._names:
            return self._names[token]
        return self._references.get(token.casefold())


_SPACES = re.compile(r"[ \t]{2,}")
_SPACE_BEFORE_MARK = re.compile(r"[ \t]+(?=[,.;:!?)\]])")
_REPEATED_MARK = re.compile(r"[,;:](?=\s*[,.;:!?])")


def _tidy(text: str) -> str:
    """Close the gaps a removed handle leaves; empty if only marks remain."""
    text = _SPACES.sub(" ", text)
    text = _SPACE_BEFORE_MARK.sub("", text)
    text = _REPEATED_MARK.sub("", text)
    text = text.strip().lstrip(",.;:!?-–— ").rstrip(",;:-–— ")
    return text if any(char.isalnum() for char in text) else ""


__all__ = [
    "ReplaceHandlesInText",
    "ReplaceHandlesInTextRequest",
    "ReplacedHandles",
    "TrimmedHandles",
]
