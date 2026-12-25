"""Zugeschnittener Weltausschnitt für V2 (ohne Modell).

Volle Einträge: Spielerfigur(en), aktueller Ort, die in der Erzählung genannten
Entitäten (``ResolveMentionedEntities`` des Spiels, nur Erzählung) und –
für V3 – die vom Modell in Schritt 1 genannten (``extra_seeds``), deren
direkte Beziehungen samt der Entität am anderen Ende und Tatsachen zu den
enthaltenen Entitäten. Alle übrigen Entitäten stehen nur als Namensliste
(Handle, Name).

Die Handles sind die der vollen Projektion des Spiels (``extraction_projection``).
Zugeschnitten wird aus deren Ausschnitt: Wozu das Spiel keine Einzelheiten
gewählt hat, steht auch hier nur in der Namensliste. Ihr Abschnitt
``[register]`` entfällt, die Namensliste ersetzt ihn.
Eine zweite Projektion mit neuer Nummerierung würde sie verschieben; deshalb
rendert das Tool nichts selbst, sondern behält die fertigen Zeilen der vollen
Projektion und lässt weg, was nicht dazugehört. Nur die Namensliste ist neu.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.resolve_mentioned_entities import (
    ResolveMentionedEntities,
    ResolveMentionedEntitiesRequest,
)
from story_game.application.select_extraction_excerpt import ExtractionExcerpt
from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.domain import StableId, WorldState

NAMES_SECTION = "other_names"
_HEADER = re.compile(r"\[(\w+)\]")
_RECORD = re.compile(r"([elf]\d+) ")


@dataclass(frozen=True, slots=True)
class TrimmedExcerpt:
    text: str
    entities: frozenset[str]
    """Handles der voll enthaltenen Entitäten."""
    links: frozenset[str]
    facts: frozenset[str]
    names: frozenset[str]
    """Handles der Entitäten, die nur in der Namensliste stehen."""
    name_hits: int
    """Entitäten des Ausschnitts, die die Erzählung nennt."""

    @property
    def visible(self) -> frozenset[str]:
        """Handles, die die Variante voll gesehen hat (ohne Namensliste)."""

        return self.entities | self.links | self.facts


def _sections(text: str, known: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Abschnitte der vollen Projektion als (Handle, Zeilentext); Folgezeilen gehören zur Zeile davor."""

    sections: dict[str, list[tuple[str, str]]] = {}
    current: list[tuple[str, str]] | None = None
    for line in text.split("\n"):
        header = _HEADER.fullmatch(line)
        if header:
            current = sections.setdefault(header.group(1), [])
            continue
        record = _RECORD.match(line)
        if current is not None and record and record.group(1) in known:
            current.append((record.group(1), line))
        elif current and line.strip():
            current[-1] = (current[-1][0], current[-1][1] + "\n" + line)
    return sections


def trim_excerpt(
    excerpt: ExtractionExcerpt,
    projection: TurnExtractionProjection,
    world: WorldState,
    narration: str,
    controlled: Iterable[StableId],
    extra_seeds: Iterable[StableId] = (),
) -> TrimmedExcerpt:
    handle_of: dict[StableId, str] = {v: k for k, v in projection.entity_handles.items()}
    mentioned = ResolveMentionedEntities().apply(ResolveMentionedEntitiesRequest(world, "", narration))
    named = {c.entity_id for c in mentioned.data if c.entity_id in handle_of} if isinstance(mentioned, Success) else set()
    frame = {*controlled, *(item.id for item in excerpt.scene_locations)}
    seeds = {item for item in frame if item in handle_of} | named | {item for item in extra_seeds if item in handle_of}

    link_handle = {v: k for k, v in projection.link_handles.items()}
    full_links: set[str] = set()
    entities = set(seeds)
    for link in excerpt.links:
        if link.source_id in seeds or link.target_id in seeds:
            full_links.add(link_handle[link.id])
            entities |= {end for end in (link.source_id, link.target_id) if end in handle_of}
    fact_handle = {v: k for k, v in projection.fact_handles.items()}
    full_facts = {
        fact_handle[fact.id] for fact in excerpt.facts if fact.subject_id is not None and fact.subject_id in entities
    }
    full_entities = {handle_of[item] for item in entities} & projection.detailed_handles
    names = {h for h in projection.entity_handles if h not in full_entities}

    known = {*projection.entity_handles, *projection.link_handles, *projection.fact_handles}
    kept = {"entities": full_entities, "relations": full_links, "facts": full_facts}
    blocks = []
    for name, records in _sections(projection.text, known).items():
        if name == "register":
            continue
        keep = kept.get(name)
        lines = [text for handle, text in records if keep is None or handle in keep]
        if lines:
            blocks.append(f"[{name}]\n" + "\n".join(lines))
    labels = {item.id: item.label for item in excerpt.register}
    listed = [f"{h} {labels[projection.entity_handles[h]]}" for h in projection.entity_handles if h in names]
    if listed:
        blocks.append(f"[{NAMES_SECTION}]\n" + "\n".join(listed))
    return TrimmedExcerpt(
        "\n\n".join(blocks) if blocks else projection.text,
        frozenset(full_entities), frozenset(full_links), frozenset(full_facts), frozenset(names), len(named),
    )
