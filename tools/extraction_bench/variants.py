"""Varianten der Extraktion als Registry.

Eine Variante ist: Ausschnitt-Bau + Prompt + Aufruffolge. Sie bekommt den
vorbereiteten Zug (Welt der Basisrevision, ausgewählter Kontext des Spiels) und
liefert einen ``VariantOutcome``. Neue Varianten (V1–V3) kommen als weitere
Klasse mit Eintrag in ``REGISTRY`` dazu; Messung, Freigabe-Prüfung, Vergleich,
Benchmarks und Report bleiben unverändert.

Vereinbarung für Varianten mit zugeschnittenem Ausschnitt: Die Handles bleiben
die der vollen Projektion des Spiels (``e3`` heißt in jeder Variante dieselbe
Entität), damit Ergebnisse vergleichbar und freigebbar sind; ``visible_handles``
nennt, welche davon die Variante gesehen hat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from story_game.application.contracts import Failure
from story_game.application.diagnostics import ContentRef, LogEvent, new_content_ref, safe_fields
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    ExtractStoryTurnChangesRequest,
)
from story_game.application.llm import (
    ExtractionPromptSelectionResolver,
    GenerationConfigurationResolver,
    PromptPackageCatalog,
    TurnChangeCandidate,
)
from story_game.application.story_prompt_sections import TurnExtractionProjection
from story_game.application.story_turn_context_models import SelectedStoryTurnContext
from story_game.domain import GameState, StableId

from .model import CallRecord, MeasuringExtractionPort, ModelRunner
from .turns import StoredTurn


@dataclass(frozen=True, slots=True)
class TurnInput:
    """Alles, was eine Variante zu einem Zug braucht (schon geladen)."""

    turn: StoredTurn
    state: GameState
    context: SelectedStoryTurnContext
    player_input: str
    controlled: tuple[StableId, ...]


@dataclass(frozen=True, slots=True)
class Services:
    catalog: PromptPackageCatalog
    resolver: GenerationConfigurationResolver
    runner: ModelRunner


@dataclass(frozen=True, slots=True)
class Excerpt:
    entities: int = 0
    links: int = 0
    facts: int = 0
    truncated: bool = False
    name_hits: int = 0


@dataclass(frozen=True, slots=True)
class EvidenceCheck:
    items: int = 0
    with_evidence: int = 0
    found: int = 0


@dataclass(slots=True)
class VariantOutcome:
    calls: list[CallRecord]
    excerpt: Excerpt
    candidate: TurnChangeCandidate | None = None
    projection: TurnExtractionProjection | None = None
    error: str | None = None
    evidence: EvidenceCheck = field(default_factory=EvidenceCheck)
    visible_handles: frozenset[str] = frozenset()


class Variant(Protocol):
    id: str
    description: str

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome: ...


class CaptureDiagnostics:
    """Fängt Analysezeilen und Ereignisse der Backend-Operationen ein (nichts wird geschrieben)."""

    def __init__(self) -> None:
        self.traced: list[tuple[str, dict[str, object]]] = []
        self.recorded: list[LogEvent] = []

    def record(self, event: LogEvent) -> None:
        self.recorded.append(event)

    def trace(self, step: str, **fields: object) -> None:
        self.traced.append((step, safe_fields(fields)))

    def content(self, kind: str, **texts: object) -> ContentRef:
        return new_content_ref()

    def lines(self, step: str) -> list[dict[str, object]]:
        return [fields for name, fields in self.traced if name == step]


def excerpt_of(capture: CaptureDiagnostics) -> Excerpt:
    projection = next(iter(capture.lines("turn_projection")), {})
    mentions = next(iter(capture.lines("narration_mentions")), {})
    handles = mentions.get("handles")
    return Excerpt(
        entities=int(projection.get("entity_count", 0)),  # type: ignore[call-overload]
        links=int(projection.get("link_count", 0)),  # type: ignore[call-overload]
        facts=int(projection.get("fact_count", 0)),  # type: ignore[call-overload]
        truncated=bool(projection.get("truncated", False)),
        name_hits=len(handles) if isinstance(handles, list) else 0,
    )


def evidence_of(capture: CaptureDiagnostics) -> EvidenceCheck:
    lines = capture.lines("evidence_check")
    return EvidenceCheck(
        items=len(lines),
        with_evidence=sum(1 for line in lines if line.get("has_evidence") is True),
        found=sum(1 for line in lines if line.get("in_narration") is True),
    )


class V0:
    """Wie heute: Projektion des Spiels, Prompt ``worldstate_extraction``, ein Aufruf."""

    id = "V0"
    description = "wie heute (volle Projektion, Prompt des Spiels, 1 Aufruf)"

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome:
        capture = CaptureDiagnostics()
        operation = ExtractStoryTurnChanges(
            ExtractionPromptSelectionResolver(services.catalog),
            services.resolver,
            MeasuringExtractionPort(services.runner),
            capture,
        )
        result = operation.apply(
            ExtractStoryTurnChangesRequest(
                turn.context, turn.state.configuration, turn.turn.narration
            )
        )
        calls = services.runner.take()
        excerpt = excerpt_of(capture)
        if isinstance(result, Failure):
            return VariantOutcome(calls, excerpt, error=result.error.kind.value)
        projection = result.data.projection
        visible = frozenset(
            (*projection.entity_handles, *projection.link_handles, *projection.fact_handles)
        )
        return VariantOutcome(
            calls,
            excerpt,
            result.data.candidate,
            projection,
            evidence=evidence_of(capture),
            visible_handles=visible,
        )


REGISTRY: dict[str, Variant] = {"V0": V0()}


def variants_from(text: str) -> list[Variant]:
    """``"V0,V1"`` → Varianten; unbekannte IDs sind ein Fehler mit Liste der bekannten."""

    chosen: list[Variant] = []
    for part in (item.strip().upper() for item in text.split(",") if item.strip()):
        if part not in REGISTRY:
            known = ", ".join(sorted(REGISTRY))
            raise ValueError(f"Unbekannte Variante {part!r}; vorhanden: {known}")
        if REGISTRY[part] not in chosen:
            chosen.append(REGISTRY[part])
    if not chosen:
        raise ValueError("Keine Variante angegeben")
    return chosen


__all__: list[Any] = [
    "REGISTRY", "Services", "TurnInput", "Variant", "VariantOutcome", "V0", "variants_from",
]
