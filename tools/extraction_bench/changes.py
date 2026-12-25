"""Änderungen ohne Text: Tupel (Bereich, Art, Handles, neu) und ihr Vergleich.

Ein Tupel beschreibt eine Änderung nur mit Bereich, Art (Entitäts- oder
Beziehungsart, bei neuen Fakten die Lebensdauer), den betroffenen Handles der Projektion und der Angabe, ob
etwas Neues beteiligt ist. Neue Einträge heißen ``+<Art>`` (z. B. ``+item``),
Einträge außerhalb der Projektion ``x<Kürzel der ID>``. Namen, Aussagen und
Belege kommen nie vor; damit lassen sich Ergebnisse der Varianten und die im
Spiel freigegebenen Änderungen ohne Text vergleichen.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace

from story_game.application.llm import CandidateLifetime, TurnChangeCandidate
from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.domain import FactLifetime, StableId, WorldState

AREAS = (
    "new_entities",
    "entity_updates",
    "added_links",
    "removed_links",
    "added_facts",
    "removed_facts",
    "deactivated_entities",
    "scene",
)

ChangeTuple = tuple[str, str, tuple[str, ...], bool]

# Dauerhafte heißen schlicht "fact", damit ältere Referenzen vergleichbar bleiben.
_CANDIDATE_FACT_KINDS = {
    CandidateLifetime.PERMANENT: "fact",
    CandidateLifetime.SCENE: "fact_scene",
    CandidateLifetime.MOMENTARY: "fact_momentary",
}
_FACT_KINDS = {FactLifetime.PERMANENT: "fact", FactLifetime.SCENE: "fact_scene"}

_HANDLE = re.compile(r"[elf]\d+")


def _inverse(handles: dict[str, StableId]) -> dict[StableId, str]:
    return {value: key for key, value in handles.items()}


def _outside(identifier: StableId) -> str:
    return "x" + str(identifier.value).replace("-", "")[:6]


def candidate_tuples(
    candidate: TurnChangeCandidate,
    projection: TurnExtractionProjection,
    world: WorldState,
) -> tuple[ChangeTuple, ...]:
    """Die Tupel eines Modellvorschlags in der Handle-Welt der Projektion."""

    new_kinds = {item.local_ref: item.kind.value for item in candidate.new_entities}

    def ref(value: str) -> tuple[str, bool]:
        if value in new_kinds:
            return f"+{new_kinds[value]}", True
        return value, False

    found: list[ChangeTuple] = [
        ("new_entities", item.kind.value, (), True) for item in candidate.new_entities
    ]
    found += [
        ("entity_updates", "update", (item.handle,), False)
        for item in candidate.entity_updates
    ]
    for link in candidate.added_links:
        source, source_new = ref(link.source_ref)
        target, target_new = ref(link.target_ref)
        found.append(
            ("added_links", link.kind.value, (source, target), source_new or target_new)
        )
    found += [
        ("removed_links", "remove", (item.handle,), False)
        for item in candidate.removed_links
    ]
    for fact in candidate.added_facts:
        subject, is_new = ref(fact.subject_ref) if fact.subject_ref else ("", False)
        found.append(("added_facts", _CANDIDATE_FACT_KINDS[fact.lifetime], (subject,), is_new))
    found += [
        ("removed_facts", "remove", (item.handle,), False)
        for item in candidate.removed_facts
    ]
    found += [
        ("deactivated_entities", "remove", (item.handle,), False)
        for item in candidate.deactivated_entities
    ]
    if candidate.scene:
        scene = tuple(ref(item.reference)[0] for item in candidate.scene)
        current = _inverse(projection.entity_handles)
        unchanged = tuple(current.get(item, _outside(item)) for item in world.scene_location_ids)
        # Die Szene zu wiederholen ist keine Änderung (Schema-Hinweis).
        if scene != unchanged:
            found.append(("scene", "set", scene, any(item.startswith("+") for item in scene)))
    return tuple(found)


def reference_tuples(
    before: WorldState,
    after: WorldState,
    projection: TurnExtractionProjection,
) -> tuple[ChangeTuple, ...]:
    """Die im Spiel freigegebenen Änderungen als Tupel, aus Welt davor und danach.

    Freigegebene Änderungen werden nicht gespeichert; sie ergeben sich aus dem
    Unterschied zweier Revisionen. Handles stammen aus der Projektion des Zugs.
    """

    entity_handles = _inverse(projection.entity_handles)
    link_handles = _inverse(projection.link_handles)
    fact_handles = _inverse(projection.fact_handles)
    old_entities = {item.id: item for item in before.entities}
    new_kinds = {
        item.id: item.kind.value for item in after.entities if item.id not in old_entities
    }

    def entity_ref(identifier: StableId) -> tuple[str, bool]:
        if identifier in new_kinds:
            return f"+{new_kinds[identifier]}", True
        return entity_handles.get(identifier, _outside(identifier)), False

    found: list[ChangeTuple] = [
        ("new_entities", kind, (), True) for kind in new_kinds.values()
    ]
    for item in after.entities:
        previous = old_entities.get(item.id)
        if previous is None:
            continue
        if previous.inactive_at is None and item.inactive_at is not None:
            found.append(("deactivated_entities", "remove", (entity_ref(item.id)[0],), False))
        if replace(previous, inactive_at=None) != replace(item, inactive_at=None):
            found.append(("entity_updates", "update", (entity_ref(item.id)[0],), False))
    old_links = {item.id for item in before.links}
    new_links = {item.id for item in after.links}
    for link in after.links:
        if link.id not in old_links:
            source, source_new = entity_ref(link.source_id)
            target, target_new = entity_ref(link.target_id)
            found.append(
                ("added_links", link.kind.value, (source, target), source_new or target_new)
            )
    for link in before.links:
        if link.id not in new_links:
            found.append(
                ("removed_links", "remove", (link_handles.get(link.id, _outside(link.id)),), False)
            )
    old_facts = {item.id for item in before.facts}
    new_facts = {item.id for item in after.facts}
    for fact in after.facts:
        if fact.id not in old_facts:
            subject, is_new = (
                entity_ref(fact.subject_id) if fact.subject_id is not None else ("", False)
            )
            found.append(("added_facts", _FACT_KINDS[fact.lifetime], (subject,), is_new))
    # Abgelaufene Szenen-Fakten bleiben in der Welt und sind keine Entfernung.
    for fact in before.facts:
        if fact.id not in new_facts:
            found.append(
                ("removed_facts", "remove", (fact_handles.get(fact.id, _outside(fact.id)),), False)
            )
    if before.scene_location_ids != after.scene_location_ids:
        scene = tuple(entity_ref(item)[0] for item in after.scene_location_ids)
        found.append(("scene", "set", scene, any(item.startswith("+") for item in scene)))
    return tuple(found)


@dataclass(frozen=True, slots=True)
class Agreement:
    """Kennzahlen eines Vergleichs zweier Tupel-Mengen (als Mehrfachmengen)."""

    same: int
    only_variant: int
    only_reference: int

    def as_json(self) -> dict[str, int]:
        return {
            "same": self.same,
            "only_variant": self.only_variant,
            "only_reference": self.only_reference,
        }


def compare(variant: tuple[ChangeTuple, ...], reference: tuple[ChangeTuple, ...]) -> Agreement:
    left, right = Counter(variant), Counter(reference)
    same = sum((left & right).values())
    return Agreement(same, sum(left.values()) - same, sum(right.values()) - same)


def outside_excerpt(
    reference: tuple[ChangeTuple, ...], visible: frozenset[str]
) -> int:
    """Wie viele Referenz-Änderungen nennen ein Handle, das die Variante nicht sah."""

    def missing(handle: str) -> bool:
        if handle.startswith("x"):
            return True
        return bool(_HANDLE.fullmatch(handle)) and handle not in visible

    return sum(1 for _, _, handles, _ in reference if any(missing(item) for item in handles))


def to_json(tuples: tuple[ChangeTuple, ...]) -> list[list[object]]:
    return [[area, kind, list(handles), new] for area, kind, handles, new in tuples]


def from_json(rows: object) -> tuple[ChangeTuple, ...]:
    result: list[ChangeTuple] = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, list) and len(row) == 4:
            area, kind, handles, new = row
            result.append((str(area), str(kind), tuple(str(h) for h in handles), bool(new)))
    return tuple(result)


def count_by_area(tuples: tuple[ChangeTuple, ...]) -> dict[str, int]:
    counts = Counter(area for area, _, _, _ in tuples)
    return {area: counts.get(area, 0) for area in AREAS}
