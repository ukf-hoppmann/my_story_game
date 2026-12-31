"""Analysis lines about one turn extraction (TASK-076).

``turn_projection`` describes the world the model saw as structure,
``narration_mentions`` names the handles the narration mentions, and
``evidence_check`` says per proposal item whether its quote stands verbatim in
the narration. All carry handles, enums, counts and flags — never a name or a
quote; those stay in the content channel.
"""

from __future__ import annotations

import re

from story_game.application.diagnostics import DiagnosticsLog, Ident
from story_game.application.llm import TurnChangeCandidate
from story_game.application.story_prompt_sections import TurnExtractionProjection

_WHITESPACE = re.compile(r"\s+")

PROPOSAL_AREAS = (
    "new_entities",
    "entity_updates",
    "added_links",
    "removed_links",
    "added_facts",
    "removed_facts",
    "deactivated_entities",
    "scene",
    "knowledge",
    "forgotten_knowledge",
)


def normalize_name(value: str) -> str:
    """Name comparison key: no case, no surrounding blanks."""

    return value.strip().casefold()


def normalize_quote(value: str) -> str:
    """Quote comparison key: blanks unified, no case."""

    return _WHITESPACE.sub(" ", value).strip().casefold()


def trace_projection(diagnostics: DiagnosticsLog, projection: TurnExtractionProjection) -> None:
    diagnostics.trace(
        "turn_projection",
        entity_count=len(projection.entity_handles),
        detailed_count=len(projection.detailed_handles),
        link_count=len(projection.link_handles),
        fact_count=len(projection.fact_handles),
        truncated=projection.truncated,
        entities=tuple(
            (Ident(handle), shape.kind, shape.role, shape.is_actor)
            for handle, shape in projection.entity_shapes.items()
        ),
        links=tuple(
            (
                Ident(handle),
                None if shape.source is None else Ident(shape.source),
                shape.kind,
                None if shape.target is None else Ident(shape.target),
            )
            for handle, shape in projection.link_shapes.items()
        ),
    )


def trace_narration_mentions(
    diagnostics: DiagnosticsLog, projection: TurnExtractionProjection, narration: str
) -> None:
    mentioned = tuple(
        Ident(handle)
        for handle, shape in projection.entity_shapes.items()
        if any(_mentions(narration, name) for name in shape.names)
    )
    diagnostics.trace(
        "narration_mentions", narration_chars=len(narration), handles=mentioned
    )


def _mentions(narration: str, name: str) -> bool:
    key = normalize_quote(name)
    if not key:
        return False
    pattern = rf"(?<!\w){re.escape(key)}(?!\w)"
    return re.search(pattern, normalize_quote(narration)) is not None


def trace_evidence(
    diagnostics: DiagnosticsLog, candidate: TurnChangeCandidate, narration: str
) -> None:
    haystack = normalize_quote(narration)
    for area in PROPOSAL_AREAS:
        for index, item in enumerate(getattr(candidate, area)):
            evidence = item.evidence
            diagnostics.trace(
                "evidence_check",
                area=Ident(area),
                index=index,
                has_evidence=evidence is not None,
                in_narration=None if evidence is None else normalize_quote(evidence) in haystack,
            )


__all__ = [
    "PROPOSAL_AREAS",
    "normalize_name",
    "normalize_quote",
    "trace_evidence",
    "trace_narration_mentions",
    "trace_projection",
]
