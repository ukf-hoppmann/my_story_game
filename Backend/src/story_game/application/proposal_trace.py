"""Analysis lines about every item of one turn proposal (TASK-076).

``proposal_item`` is written once per item, ``proposal_summary`` once per
proposal. A model-written reference appears only as its form, whether it
resolved, and the type and actor flag of what it resolved to. For a reference
that does not resolve, the proposal is compared with the names and aliases of
the whole world: a hit is reported as the handle of the entity (when it is part
of the turn's context) or as ``matched_outside_context``. For the ``same_as``
of a new entity only its state is written, plus the handle when it is valid.
Names, aliases,
quotes and statements stay out; only counts, lengths, enums and handles remain.
"""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.diagnostics import DiagnosticsLog, Ident, ref_shape
from story_game.application.extraction_trace import PROPOSAL_AREAS, normalize_name
from story_game.application.llm import TurnChangeCandidate
from story_game.application.world_approval.redirect_duplicate_entities import same_kind
from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.domain import EntityKind, WorldEntity

@dataclass(frozen=True, slots=True)
class _Known:
    kind: EntityKind
    actor: bool
    new: bool


class _RefDescriber:
    def __init__(
        self,
        candidate: TurnChangeCandidate,
        projection: TurnExtractionProjection,
        world_entities: tuple[WorldEntity, ...],
    ) -> None:
        self._known: dict[str, _Known] = {
            handle: _Known(shape.kind, shape.is_actor, False)
            for handle, shape in projection.entity_shapes.items()
        }
        for item in candidate.new_entities:
            self._known.setdefault(item.local_ref, _Known(item.kind, False, True))
        self._shapes = projection.entity_shapes
        self._handle_by_id = {
            entity_id: handle for handle, entity_id in projection.entity_handles.items()
        }
        self._names: dict[str, list[WorldEntity]] = {}
        for entity in world_entities:
            for name in (entity.label, *entity.aliases):
                self._names.setdefault(normalize_name(name), []).append(entity)

    def matches(self, name: str) -> tuple[WorldEntity, ...]:
        found: dict[object, WorldEntity] = {}
        for entity in self._names.get(normalize_name(name), ()):
            found[entity.id] = entity
        return tuple(found.values())

    def handle(self, entity: WorldEntity) -> str | None:
        return self._handle_by_id.get(entity.id)

    def describe(self, prefix: str, ref: str) -> dict[str, object]:
        known = self._known.get(ref)
        fields: dict[str, object] = {
            f"{prefix}_ref_shape": ref_shape(ref),
            f"{prefix}_resolved": known is not None,
            f"{prefix}_kind": None if known is None else known.kind,
            f"{prefix}_actor": None if known is None else known.actor,
            f"{prefix}_new": None if known is None else known.new,
        }
        if known is None:
            fields.update(self._name_hit(prefix, ref))
        return fields

    def _name_hit(self, prefix: str, ref: str) -> dict[str, object]:
        found = self.matches(ref)
        handles = [self.handle(entity) for entity in found]
        in_context = [handle for handle in handles if handle is not None]
        return {
            f"{prefix}_match_count": len(found),
            f"{prefix}_name_match": (
                Ident(in_context[0]) if len(found) == 1 and in_context else None
            ),
            f"{prefix}_matched_outside_context": len(in_context) < len(found),
        }

    def same_as(self, kind: EntityKind, value: str | None) -> dict[str, object]:
        """What the model's ``same_as`` is worth; its text never gets out."""
        shape = None if value is None else self._shapes.get(value)
        if value is None:
            state = "none"
        elif shape is None:
            state = "unknown"
        else:
            state = "valid" if same_kind(kind, shape.kind) else "wrong_kind"
        return {
            "same_as_state": Ident(state),
            "same_as": Ident(value) if value is not None and state == "valid" else None,
        }

    def same_name(self, label: str) -> dict[str, object]:
        found = self.matches(label)
        in_context = [h for h in (self.handle(e) for e in found) if h is not None]
        return {
            "same_name_count": len(found),
            "same_name_as": Ident(in_context[0]) if len(found) == 1 and in_context else None,
            "same_name_outside_context": len(in_context) < len(found),
        }


def trace_proposal(
    diagnostics: DiagnosticsLog,
    candidate: TurnChangeCandidate,
    projection: TurnExtractionProjection,
    world_entities: tuple[WorldEntity, ...],
) -> None:
    refs = _RefDescriber(candidate, projection, world_entities)
    counts: dict[str, int] = {}
    for area in PROPOSAL_AREAS:
        items = getattr(candidate, area)
        counts[area] = len(items)
        for index, item in enumerate(items):
            diagnostics.trace(
                "proposal_item",
                area=Ident(area),
                index=index,
                **_item_fields(area, item, refs, projection),
            )
    diagnostics.trace("proposal_summary", total=sum(counts.values()), **counts)


def _item_fields(area, item, refs: _RefDescriber, projection) -> dict[str, object]:
    if area == "new_entities":
        return {
            "kind": item.kind,
            "role": None,  # the extraction proposes no actor role (see CreateEntity)
            "actor": False,
            "alias_count": len(item.aliases),
            "local_ref_shape": ref_shape(item.local_ref),
            **refs.same_name(item.label),
            **refs.same_as(item.kind, item.same_as),
        }
    if area == "entity_updates":
        changed = tuple(
            Ident(name)
            for name in (
                "new_name", "new_conditions", "ended_conditions", "aliases", "profile"
            )
            if getattr(item, name)
            or (name == "aliases" and item.aliases is not None)
        )
        return {"changed_fields": changed, **refs.describe("handle", item.handle)}
    if area == "added_links":
        return {
            "kind": item.kind,
            "quantity": item.quantity,
            "description_chars": len(item.description),
            **refs.describe("source", item.source_ref),
            **refs.describe("target", item.target_ref),
        }
    if area == "added_facts":
        fields: dict[str, object] = {"statement_chars": len(item.statement)}
        if item.subject_ref is not None:
            fields.update(refs.describe("subject", item.subject_ref))
        return fields
    if area in ("knowledge", "forgotten_knowledge"):
        fields = dict(refs.describe("knower", item.knower_ref))
        if item.fact_handle is not None:
            fields.update(_removal(item.fact_handle, projection.fact_handles))
        return fields
    if area == "removed_links":
        return _removal(item.handle, projection.link_handles)
    if area == "removed_facts":
        return _removal(item.handle, projection.fact_handles)
    if area == "deactivated_entities":
        return _removal(item.handle, projection.entity_handles)
    return refs.describe("scene", item.reference)


def _removal(handle: str, known: dict) -> dict[str, object]:
    return {"handle_ref_shape": ref_shape(handle), "handle_resolved": handle in known}


__all__ = ["trace_proposal"]
