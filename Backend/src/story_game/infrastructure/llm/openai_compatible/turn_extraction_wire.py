"""Provider-agnostic structured-output mapping for one turn's change proposal."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateItemType,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    PART_AREAS,
    ExtractionPart,
    LLMGenerationCall,
    TurnChangeCandidate,
    TurnExtractionRequest,
)
from story_game.domain import EntityKind, RelationKind

from ..json_schema import strict_json_schema
from .models import ChatMessage, ChatRequest, JsonSchema
from story_game.utils.logging.router import LogRouter

from .wire_condition import WireCondition, conditions_from_wire
from .wire_link import normalize_link_quantity
from .wire_profile import PROFILE_FIELD, WireProfile, profile_from_wire


class _WireModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


_EVIDENCE = Field(
    description=(
        "Verbatim quote from the narration that shows this change happened. "
        "Quote exactly; never paraphrase and never invent."
    ),
)


class _WireNewEntity(_WireModel):
    local_ref: str = Field(
        min_length=1,
        description="New short reference for an entity that did not exist before.",
    )
    kind: Literal["character", "location", "item", "creature", "faction"]
    label: str = Field(min_length=1)
    same_as: str | None = Field(
        description=(
            "Handle of the register entry that denotes the same thing, also "
            "under another name; otherwise null."
        ),
    )
    item_type: Literal["ding", "teil", "wirkung", "geste", "kulisse"] | None = Field(
        description="What an item is; null for every other kind.",
    )
    description: str = ""
    profile: WireProfile | None = PROFILE_FIELD
    conditions: list[WireCondition]
    aliases: list[str]


class _WireEntityUpdate(_WireModel):
    handle: str = Field(
        min_length=1,
        description="Handle of an entity listed in the world excerpt.",
    )
    new_name: str | None = Field(
        default=None,
        description=(
            "Only for a character: its proper name, when the narration states it "
            "and the excerpt does not list it yet; else null."
        ),
    )
    new_conditions: list[WireCondition]
    ended_conditions: list[str] = Field(
        description="Names of existing conditions that no longer apply."
    )
    aliases: list[str] | None = None
    profile: WireProfile | None = PROFILE_FIELD


class _WireLink(_WireModel):
    source_ref: str = Field(
        min_length=1,
        description="One handle from the excerpt or one local_ref of a new entity.",
    )
    target_ref: str = Field(
        min_length=1,
        description="One handle from the excerpt or one local_ref of a new entity.",
    )
    kind: Literal[
        "located_in",
        "possesses",
        "contains",
        "member_of",
        "knows",
        "allied_with",
        "hostile_to",
        "related_to",
    ]
    quantity: int | None = Field(default=None, ge=1)
    description: str = ""


class _WireFact(_WireModel):
    statement: str = Field(min_length=1)
    subject_ref: str | None = Field(
        default=None,
        description=(
            "One handle or local_ref; null when the fact has no single subject. "
            "Never combine references."
        ),
    )
    lifetime: Literal["momentan", "szene", "dauerhaft"]


class _WireRemoval(_WireModel):
    handle: str = Field(min_length=1)


class _WireSceneReference(_WireModel):
    reference: str = Field(
        min_length=1,
        description="Handle or local_ref of a location.",
    )


class _WireNewEntityWithEvidence(_WireNewEntity):
    evidence: str = _EVIDENCE


class _WireEntityUpdateWithEvidence(_WireEntityUpdate):
    evidence: str = _EVIDENCE


class _WireLinkWithEvidence(_WireLink):
    evidence: str = _EVIDENCE


class _WireFactWithEvidence(_WireFact):
    evidence: str = _EVIDENCE


class _WireRemovalWithEvidence(_WireRemoval):
    evidence: str = _EVIDENCE


class _WireSceneReferenceWithEvidence(_WireSceneReference):
    evidence: str = _EVIDENCE


class _WireCandidate(_WireModel):
    # ``Sequence``, not ``list``: the variant with evidence narrows the items.
    new_entities: Sequence[_WireNewEntity]
    entity_updates: Sequence[_WireEntityUpdate]
    added_links: Sequence[_WireLink]
    removed_links: Sequence[_WireRemoval] = Field(
        description="Relations the narration ended, e.g. a place that was left."
    )
    added_facts: Sequence[_WireFact]
    removed_facts: Sequence[_WireRemoval] = Field(
        description="Facts the narration made untrue."
    )
    deactivated_entities: Sequence[_WireRemoval] = Field(
        description=(
            "Items the narration used up or destroyed, so they no longer exist. "
            "Not for items that were only handed over or put down."
        )
    )
    scene: Sequence[_WireSceneReference] = Field(
        description=(
            "Where the narration looks after this turn, most relevant first. "
            "Repeat the current scene when it did not move; use an empty list "
            "only when no location applies at all."
        )
    )


class _WireCandidateWithEvidence(_WireCandidate):
    new_entities: list[_WireNewEntityWithEvidence]
    entity_updates: list[_WireEntityUpdateWithEvidence]
    added_links: list[_WireLinkWithEvidence]
    removed_links: list[_WireRemovalWithEvidence]
    added_facts: list[_WireFactWithEvidence]
    removed_facts: list[_WireRemovalWithEvidence]
    deactivated_entities: list[_WireRemovalWithEvidence]
    scene: list[_WireSceneReferenceWithEvidence]


_LIFETIMES = {
    "momentan": CandidateLifetime.MOMENTARY,
    "szene": CandidateLifetime.SCENE,
    "dauerhaft": CandidateLifetime.PERMANENT,
}
"""The wire words are German: the prompt names exactly these."""

_ITEM_TYPES = {
    "ding": CandidateItemType.THING,
    "teil": CandidateItemType.PART,
    "wirkung": CandidateItemType.EFFECT,
    "geste": CandidateItemType.GESTURE,
    "kulisse": CandidateItemType.SCENERY,
}


def build_request(call: LLMGenerationCall[TurnExtractionRequest]) -> ChatRequest:
    parts = call.request.parts
    wire_model = _wire_model(call.request)
    schema = strict_json_schema(wire_model)
    name = "turn_changes"
    if set(parts) != set(ExtractionPart):
        name += "".join(f"_{part.value}" for part in parts)
        if ExtractionPart.ENTITIES not in parts:
            _refer_to_new_entities_by_name(schema)
    return ChatRequest(
        model=call.model_selection.model_id,
        messages=_messages_for(call.request),
        temperature=call.generation_options.temperature,
        max_tokens=call.generation_options.max_output_tokens,
        response_format=JsonSchema(name=name, strict=True, schema=schema),
    )


def parse_response(
    call: LLMGenerationCall[TurnExtractionRequest],
    text: str,
    *,
    call_id: str | None,
    router: LogRouter,
) -> TurnChangeCandidate:
    answer = _wire_model(call.request).model_validate_json(text)
    wire = _full_model(call.request).model_construct(
        _fields_set=None,
        **{area: getattr(answer, area, []) for area in _WireCandidate.model_fields},
    )
    return _candidate_from_wire(wire, call_id, router)


def _full_model(request: TurnExtractionRequest) -> type[_WireCandidate]:
    return _WireCandidateWithEvidence if request.with_evidence else _WireCandidate


def _wire_model(request: TurnExtractionRequest) -> type[_WireModel]:
    """The full schema, or only the areas of the requested parts."""
    full = _full_model(request)
    if set(request.parts) == set(ExtractionPart):
        return full
    areas = {area for part in request.parts for area in PART_AREAS[part]}
    # ``Any``: pydantic's field definitions are built at run time; with a
    # precise value type no overload of ``create_model`` matches.
    fields: dict[str, Any] = {
        name: (field.annotation, field)
        for name, field in full.model_fields.items()
        if name in areas
    }
    return create_model("_WirePartCandidate", __base__=_WireModel, **fields)


def _refer_to_new_entities_by_name(node: object) -> None:
    """A call without the entities part has no local references to give."""
    if isinstance(node, dict):
        text = node.get("description")
        if isinstance(text, str):
            node["description"] = text.replace(
                "local_ref of a new entity", "name of a new entity"
            ).replace("local_ref", "name of a new entity")
        for value in node.values():
            _refer_to_new_entities_by_name(value)
    elif isinstance(node, list):
        for value in node:
            _refer_to_new_entities_by_name(value)


def _messages_for(request: TurnExtractionRequest) -> tuple[ChatMessage, ...]:
    sections = (
        "[language]\n" + request.language,
        "[world_state]\n" + request.world_state,
        "[narration]\n" + request.narration,
    )
    return (
        ChatMessage(role="system", content="\n\n".join(request.system_prompts)),
        ChatMessage(role="user", content="\n\n".join(sections)),
    )


def _candidate_from_wire(
    wire: _WireCandidate, call_id: str | None, router: LogRouter
) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        new_entities=tuple(
            CandidateEntity(
                item.local_ref,
                EntityKind(item.kind),
                item.label,
                item.description,
                conditions_from_wire(item.conditions),
                tuple(item.aliases),
                _evidence(item),
                item.same_as,
                None if item.item_type is None else _ITEM_TYPES[item.item_type],
                profile_from_wire(item.profile),
            )
            for item in wire.new_entities
        ),
        entity_updates=tuple(
            CandidateEntityUpdate(
                item.handle,
                conditions_from_wire(item.new_conditions),
                tuple(item.ended_conditions),
                None if item.aliases is None else tuple(item.aliases),
                _evidence(item),
                profile_from_wire(item.profile),
                item.new_name or "",
            )
            for item in wire.entity_updates
        ),
        added_links=tuple(
            CandidateLink(
                item.source_ref,
                item.target_ref,
                RelationKind(item.kind),
                normalize_link_quantity(
                    item.kind,
                    item.quantity,
                    item.source_ref,
                    item.target_ref,
                    call_id=call_id,
                    router=router,
                ),
                item.description,
                _evidence(item),
            )
            for item in wire.added_links
        ),
        removed_links=_removals(wire.removed_links),
        added_facts=tuple(
            CandidateFact(
                item.statement,
                item.subject_ref,
                _evidence(item),
                _LIFETIMES[item.lifetime],
            )
            for item in wire.added_facts
        ),
        removed_facts=_removals(wire.removed_facts),
        deactivated_entities=_removals(wire.deactivated_entities),
        scene=tuple(
            CandidateSceneReference(item.reference, _evidence(item))
            for item in wire.scene
        ),
    )


def _evidence(item: _WireModel) -> str | None:
    """Only the evidence-bearing schema variant carries a justification."""
    return getattr(item, "evidence", None)


def _removals(items: Sequence[_WireRemoval]) -> tuple[CandidateRemoval, ...]:
    return tuple(CandidateRemoval(item.handle, _evidence(item)) for item in items)


__all__ = ["build_request", "parse_response"]
