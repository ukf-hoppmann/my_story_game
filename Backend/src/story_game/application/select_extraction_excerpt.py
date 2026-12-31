"""Select the slice of the world the turn extraction compares a narration with."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import IntEnum

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.expand_one_hop import ExpandOneHop, ExpandOneHopRequest
from story_game.application.resolve_mentioned_entities import (
    ResolveMentionedEntities,
    ResolveMentionedEntitiesRequest,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_context_models import (
    EntityCandidate,
    SelectionPriority,
)
from story_game.domain import (
    EntityLink,
    Fact,
    KnowledgeEntry,
    StableId,
    WorldEntity,
    WorldState,
)


_MIN_WORD = 4
"""Shorter words (articles, pronouns) say nothing about which entry is meant."""

_ENDINGS = ("en", "es", "n", "s", "e")
"""Endings cut before comparing, longest first; the stem keeps ``_MIN_WORD``."""

_WORD = re.compile(r"[^\W\d_]+")


@dataclass(frozen=True, slots=True)
class ExtractionExcerptLimits:
    """Every count limit of the extraction excerpt."""

    max_detailed: int = 15
    max_facts: int = 20
    max_register: int = 100

    def __post_init__(self) -> None:
        if min(self.max_detailed, self.max_facts) < 1:
            raise ValueError("max_detailed und max_facts müssen positiv sein")
        if self.max_register < self.max_detailed:
            raise ValueError("max_register darf nicht kleiner als max_detailed sein")


@dataclass(frozen=True, slots=True)
class SelectExtractionExcerptRequest:
    """The world, who the caller steers and the new narration; no player input."""

    world: WorldState
    controlled_entity_ids: tuple[StableId, ...]
    narration: str


@dataclass(frozen=True, slots=True)
class ExtractionExcerpt:
    """Complete domain values, each tuple in world order.

    ``register`` lists what exists; ``detailed`` is the part of it the model
    gets to see in full.
    """

    register: tuple[WorldEntity, ...]
    detailed: tuple[WorldEntity, ...]
    scene_locations: tuple[WorldEntity, ...]
    links: tuple[EntityLink, ...]
    facts: tuple[Fact, ...]
    knowledge: tuple[KnowledgeEntry, ...]
    """Who of the register still knows one of ``facts``."""
    truncated: bool
    """Whether any limit left something out."""
    register_truncated: bool
    """Whether entries are missing from the register itself."""


class _Rank(IntEnum):
    """Who gets details first under a tight limit; lower is more important."""

    FRAME = 0
    NAME = 1
    HEAD_NOUN = 2
    NEIGHBOUR = 3


class SelectExtractionExcerpt:
    """Choose what the extraction compares the new narration with.

    Deterministic, without a model call and without the player's input
    (scope ``story-turn``, rule 3).
    """

    def __init__(
        self,
        mentioned_entities: ResolveMentionedEntities,
        one_hop: ExpandOneHop,
        limits: ExtractionExcerptLimits = ExtractionExcerptLimits(),
    ) -> None:
        self._mentioned_entities = mentioned_entities
        self._one_hop = one_hop
        self._limits = limits

    def apply(
        self, request: SelectExtractionExcerptRequest
    ) -> OperationResult[ExtractionExcerpt, ContextSelectionError]:
        world = request.world
        mentioned = self._mentioned_entities.apply(
            ResolveMentionedEntitiesRequest(world, "", request.narration)
        )
        if isinstance(mentioned, Failure):
            return mentioned
        ranks = _starting_points(request, mentioned.data)
        starting = frozenset(ranks)

        hop = self._one_hop.apply(
            ExpandOneHopRequest(
                world,
                tuple(
                    EntityCandidate(entity_id, SelectionPriority.ALWAYS, "Ausgangspunkt")
                    for entity_id in ranks
                ),
            )
        )
        if isinstance(hop, Failure):
            return hop
        for candidate in hop.data:
            ranks.setdefault(candidate.entity_id, _Rank.NEIGHBOUR)

        return Success(self._limited(world, starting, ranks))

    def _limited(
        self,
        world: WorldState,
        starting: frozenset[StableId],
        ranks: dict[StableId, _Rank],
    ) -> ExtractionExcerpt:
        order = {item.id: index for index, item in enumerate(world.active_entities)}
        chosen = sorted(
            (entity_id for entity_id in ranks if entity_id in order),
            key=lambda entity_id: (ranks[entity_id], order[entity_id]),
        )
        detailed = set(chosen[: self._limits.max_detailed])
        newest_others = [
            entity_id for entity_id in reversed(order) if entity_id not in ranks
        ]
        listed = set([*chosen, *newest_others][: self._limits.max_register])

        facts = tuple(
            fact
            for fact in world.active_facts
            if fact.subject_id is None or fact.subject_id in detailed
        )
        register_truncated = len(listed) < len(order)
        truncated = (
            register_truncated
            or len(detailed) < len(chosen)
            or len(facts) > self._limits.max_facts
        )
        entities = {item.id: item for item in world.active_entities}
        shown = facts[-self._limits.max_facts :]
        shown_ids = {fact.id for fact in shown}
        return ExtractionExcerpt(
            register=tuple(x for x in world.active_entities if x.id in listed),
            detailed=tuple(x for x in world.active_entities if x.id in detailed),
            scene_locations=tuple(
                entities[x] for x in world.scene_location_ids if x in detailed
            ),
            links=tuple(
                link
                for link in world.active_links
                if (link.source_id in starting or link.target_id in starting)
                and link.source_id in listed
                and link.target_id in listed
            ),
            facts=shown,
            knowledge=tuple(
                entry
                for entry in world.active_knowledge
                if entry.fact_id in shown_ids and entry.actor_id in listed
            ),
            truncated=truncated,
            register_truncated=register_truncated,
        )


def build_extraction_excerpt_selection(
    limits: ExtractionExcerptLimits = ExtractionExcerptLimits(),
) -> SelectExtractionExcerpt:
    """Wire the default selection so callers need not know its steps."""
    return SelectExtractionExcerpt(ResolveMentionedEntities(), ExpandOneHop(), limits)


def _starting_points(
    request: SelectExtractionExcerptRequest,
    mentioned: tuple[EntityCandidate, ...],
) -> dict[StableId, _Rank]:
    """Player, scene and whatever the narration names, with the best rank each."""
    world = request.world
    named = {candidate.entity_id for candidate in mentioned}
    frame = {*request.controlled_entity_ids, *world.scene_location_ids}
    ranks: dict[StableId, _Rank] = {}
    for entity in world.active_entities:
        if entity.id in frame:
            ranks[entity.id] = _Rank.FRAME
        elif entity.id in named:
            ranks[entity.id] = _Rank.NAME
        elif shares_head_noun((entity.label, *entity.aliases), request.narration):
            ranks[entity.id] = _Rank.HEAD_NOUN
    return ranks


def shares_head_noun(names: tuple[str, ...], narration: str) -> bool:
    """Whether a capitalised word of a name recurs in the narration.

    Finds inflected descriptive names that the whole-name match misses, also
    inside a compound. A hit too many only costs text, so this serves the
    selection alone and never decides that two things are the same.
    """
    mentioned = _stems(narration)
    return any(
        stem.endswith(other) or other.endswith(stem)
        for name in names
        for stem in _stems(name)
        for other in mentioned
    )


def _stems(text: str) -> set[str]:
    return {
        _stem(word)
        for word in _WORD.findall(text)
        if word[0].isupper() and len(word) >= _MIN_WORD
    }


def _stem(word: str) -> str:
    folded = word.casefold()
    for ending in _ENDINGS:
        if folded.endswith(ending) and len(folded) - len(ending) >= _MIN_WORD:
            return folded[: -len(ending)]
    return folded
