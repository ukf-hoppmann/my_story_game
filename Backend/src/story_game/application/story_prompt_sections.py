"""Render prepared application meaning into the model's text sections.

The stored `PromptProfile` holds option IDs such as ``dark_fantasy``. Only their
resolved descriptions may reach a model, because a provider adapter must not
interpret the project's own option IDs. These functions turn already resolved
application values into the plain text the model request carries.

They are plain functions on purpose: no collaborators, no failure modes, and no
step a workflow delegates to in a visible order.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from story_game.application.llm import StoryPromptSelection
from story_game.application.llm.turn_text import exchange_text
from story_game.application.profile_text import profile_text
from story_game.application.select_extraction_excerpt import ExtractionExcerpt
from story_game.application.story_turn_context_models import SelectedStoryTurnContext
from story_game.domain import (
    ActorRole,
    EntityKind,
    EntityLink,
    Fact,
    Goal,
    GoalKind,
    KnowledgeEntry,
    RelationKind,
    StableId,
    StorySummarySegment,
    StoryTurn,
    WorldEntity,
    WorldRule,
)


_NO_WORLD_DATA = "Es sind noch keine relevanten Weltdaten bekannt."
"""Stands in for an empty selection.

Director control may legitimately reach a turn with nothing selected, while the
model request rejects empty text. Saying so plainly beats failing the turn.
"""

_NO_STORY_YET = "Es gibt noch keine erzählte Vorgeschichte."

_REGISTER_CUT = "(weitere Einträge fehlen)"
_ALIAS_SEPARATOR = " | "
_GOAL_KIND_NAMES = {GoalKind.MAIN: "Hauptquest", GoalKind.SIDE: "Nebenquest"}

def configuration_text(selection: StoryPromptSelection) -> str:
    """Render resolved prompt meaning without exposing option IDs to the adapter."""
    return "\n".join(
        (
            f"Sprache: {selection.language}",
            *(f"{item.category_id}: {item.description}" for item in selection.options),
            "Erzählerische Grenzen: " + "; ".join(selection.narrative_boundaries),
        )
    )


def world_state_text(context: SelectedStoryTurnContext) -> str:
    """Render the selected world slice as named sections.

    Visibility is deliberately not shown. The slice contains hidden facts so the
    model can steer towards them, and how it may use them is a prompting
    question that is still open.
    """
    labels = {entity.id: entity.label for entity in context.entities}
    sections = (
        ("scene", tuple(entity_line(item) for item in context.scene_locations)),
        ("entities", tuple(entity_line(item) for item in context.entities)),
        ("relations", tuple(_link_line(item, labels) for item in context.links)),
        (
            "facts",
            tuple(
                fact_line(item, labels, _knowers(item, context.knowledge, labels))
                for item in context.facts
            ),
        ),
        ("rules", tuple(_rule_line(item) for item in context.rules)),
        ("goals", tuple(goal_line(item, labels) for item in context.goals)),
    )
    rendered = tuple(
        _section(name, lines) for name, lines in sections if lines
    )
    return "\n\n".join(rendered) if rendered else _NO_WORLD_DATA


def story_state_text(context: SelectedStoryTurnContext) -> str:
    """Render the summary segment chain and the most recent turns, in order."""
    return story_history_text(context.summaries, context.recent_turns)


def story_history_text(
    summaries: tuple[StorySummarySegment, ...], recent_turns: tuple[StoryTurn, ...]
) -> str:
    """The told story so far, for every call that reads it."""
    parts: list[str] = []
    if summaries:
        parts.append(
            _section("summary", tuple(segment.text for segment in summaries))
        )
    turns = tuple(
        f"Zug {turn.sequence.value}\n{exchange_text(turn.player_input, turn.narration)}"
        for turn in recent_turns
    )
    if turns:
        parts.append(_section("recent_turns", turns))
    return "\n\n".join(parts) if parts else _NO_STORY_YET


@dataclass(frozen=True, slots=True)
class EntityShape:
    """Structure of one projected entity: what the model saw behind a handle.

    ``names`` (label and aliases) lets the Application match model-written
    references and narration mentions; it is never logged.
    """

    kind: EntityKind
    role: ActorRole | None
    names: tuple[str, ...] = field(repr=False)

    @property
    def is_actor(self) -> bool:
        return self.role is not None


@dataclass(frozen=True, slots=True)
class LinkShape:
    """Structure of one projected link as handles; ``None`` if an end is outside."""

    source: str | None
    kind: RelationKind
    target: str | None


@dataclass(frozen=True, slots=True)
class TurnExtractionProjection:
    """The comparison text plus the handles it hands out for this one turn.

    Extraction has to address existing objects unambiguously, which the story
    projection cannot do: it shows labels only, and equally named entities are
    allowed. Short handles beat stable IDs here because they cost far fewer
    tokens and a local model mistyping one long identifier would otherwise
    discard the whole turn.
    """

    text: str
    entity_handles: dict[str, StableId]
    """Every entry of the register."""
    link_handles: dict[str, StableId]
    fact_handles: dict[str, StableId]
    entity_shapes: dict[str, EntityShape] = field(default_factory=dict)
    link_shapes: dict[str, LinkShape] = field(default_factory=dict)
    truncated: bool = False
    detailed_handles: frozenset[str] = frozenset()
    """The entries of the register that are also shown in full."""
    sections: dict[str, str] = field(default_factory=dict)
    """``text`` by section, for a call that only needs a part of the world."""

    def text_for(self, names: set[str]) -> str:
        """The sections in ``names``, in the order of the full text."""
        chosen = [text for name, text in self.sections.items() if name in names]
        return "\n\n".join(chosen) if chosen else _NO_WORLD_DATA


def extraction_projection(excerpt: ExtractionExcerpt) -> TurnExtractionProjection:
    """Render the extraction excerpt with a handle on every addressable object.

    ``[register]`` names everything that exists, ``[entities]`` describes the
    detailed part of it under the same handles.
    """
    entity_handles = {f"e{index}": item.id for index, item in enumerate(excerpt.register, 1)}
    link_handles = {f"l{index}": item.id for index, item in enumerate(excerpt.links, 1)}
    fact_handles = {f"f{index}": item.id for index, item in enumerate(excerpt.facts, 1)}
    labels = {item.id: item.label for item in excerpt.register}
    by_id = {value: key for key, value in entity_handles.items()}

    scene = tuple(f"{by_id[item.id]} {item.label}" for item in excerpt.scene_locations)
    register = tuple(
        register_line(by_id[item.id], item.kind, (item.label, *item.aliases))
        for item in excerpt.register
    )
    if excerpt.register_truncated:
        register += (_REGISTER_CUT,)
    entities = tuple(f"{by_id[item.id]} {entity_line(item)}" for item in excerpt.detailed)
    links = tuple(
        f"{handle} {_link_line(link, labels)}"
        for handle, link in zip(link_handles, excerpt.links)
    )
    facts = tuple(
        f"{handle} {fact_line(fact, labels, _knowers(fact, excerpt.knowledge, labels))}"
        for handle, fact in zip(fact_handles, excerpt.facts)
    )
    sections = {
        name: _section(name, lines)
        for name, lines in (
            ("scene", scene),
            ("register", register),
            ("entities", entities),
            ("relations", links),
            ("facts", facts),
        )
        if lines
    }
    return TurnExtractionProjection(
        text="\n\n".join(sections.values()) if sections else _NO_WORLD_DATA,
        sections=sections,
        entity_handles=entity_handles,
        link_handles=link_handles,
        fact_handles=fact_handles,
        entity_shapes={
            by_id[item.id]: _entity_shape(item) for item in excerpt.register
        },
        link_shapes={
            handle: _link_shape(link, by_id)
            for handle, link in zip(link_handles, excerpt.links)
        },
        truncated=excerpt.truncated,
        detailed_handles=frozenset(by_id[item.id] for item in excerpt.detailed),
    )


def register_line(handle: str, kind: EntityKind, names: tuple[str, ...]) -> str:
    """``e3 character Bertram | der Wirt; Wirt``: label first, then the aliases."""
    label, *aliases = names
    line = f"{handle} {kind.value} {label}"
    if aliases:
        line += _ALIAS_SEPARATOR + "; ".join(aliases)
    return line


def _entity_shape(entity: WorldEntity) -> EntityShape:
    return EntityShape(
        kind=entity.kind,
        role=None if entity.actor is None else entity.actor.role,
        names=(entity.label, *entity.aliases),
    )


def _link_shape(link: EntityLink, handles: dict[StableId, str]) -> LinkShape:
    return LinkShape(
        source=handles.get(link.source_id),
        kind=link.kind,
        target=handles.get(link.target_id),
    )


def _section(name: str, lines: tuple[str, ...]) -> str:
    return f"[{name}]\n" + "\n".join(lines)


def entity_line(entity: WorldEntity) -> str:
    parts = [f"{entity.label} ({entity.kind.value})"]
    # Never the technical role: a model copied "player" into the background.
    if entity.actor is not None and entity.actor.role is ActorRole.PLAYER:
        parts.append("Spielerfigur")
    if entity.aliases:
        parts.append("auch genannt: " + ", ".join(entity.aliases))
    if profile := profile_text(entity.profile):
        parts.append(profile)
    if entity.description:
        parts.append(entity.description)
    if entity.conditions:
        parts.append(
            "Zustand: " + ", ".join(condition.name for condition in entity.conditions)
        )
    return " — ".join(parts)


def _link_line(link: EntityLink, labels: dict[StableId, str]) -> str:
    line = (
        f"{_label(link.source_id, labels)} {link.kind.value} "
        f"{_label(link.target_id, labels)}"
    )
    if link.quantity is not None:
        line += f" (Menge: {link.quantity})"
    if link.description:
        line += f" — {link.description}"
    return line


def fact_line(
    fact: Fact, labels: dict[StableId, str], knowers: tuple[str, ...] = ()
) -> str:
    """``Bertram: Er schuldet Geld. (wissen: Mira, Jonas)``."""
    line = fact.statement
    if fact.subject_id is not None:
        line = f"{_label(fact.subject_id, labels)}: {line}"
    if knowers:
        line += f" (wissen: {', '.join(knowers)})"
    return line


def _knowers(
    fact: Fact,
    knowledge: tuple[KnowledgeEntry, ...],
    labels: dict[StableId, str],
) -> tuple[str, ...]:
    """Who of the selected entities knows ``fact``."""
    return tuple(
        _label(entry.actor_id, labels)
        for entry in knowledge
        if entry.fact_id == fact.id
    )


def _rule_line(rule: WorldRule) -> str:
    return rule.statement


def goal_line(goal: Goal, labels: dict[StableId, str]) -> str:
    """``Jonas finden (Hauptquest von Mira) — …``; only open goals get here."""
    # An owner that is no longer active is not part of the slice and not named.
    owners = ", ".join(
        labels[entity_id] for entity_id in goal.owner_entity_ids if entity_id in labels
    )
    of_whom = f"von {owners}" if owners else "der Geschichte"
    line = f"{goal.title} ({_GOAL_KIND_NAMES[goal.kind]} {of_whom}) — {goal.description}"
    if len(goal.stages) == 1 and goal.stages[0].target == 1:
        return line
    stages = "; ".join(
        f"{stage.text} ({stage_status(stage.target, tuple(e.name for e in stage.entries))})"
        for stage in goal.stages
    )
    return f"{line} — Etappen: {stages}"


def stage_status(target: int, names: tuple[str, ...]) -> str:
    """``1 von 3: Zaun repariert``; how far one stage of a quest is."""
    status = f"{len(names)} von {target}"
    return f"{status}: {', '.join(names)}" if names else status


def _label(entity_id: StableId, labels: dict[StableId, str]) -> str:
    return labels.get(entity_id, str(entity_id))


__all__ = [
    "EntityShape",
    "LinkShape",
    "TurnExtractionProjection",
    "configuration_text",
    "extraction_projection",
    "entity_line",
    "fact_line",
    "goal_line",
    "register_line",
    "stage_status",
    "story_history_text",
    "story_state_text",
    "world_state_text",
]
