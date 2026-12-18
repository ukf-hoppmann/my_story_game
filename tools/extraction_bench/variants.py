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
from pathlib import Path
from typing import Any, Protocol

from story_game.application.contracts import Failure
from story_game.application.diagnostics import ContentRef, LogEvent, new_content_ref, safe_fields
from story_game.application.extraction_trace import (
    trace_evidence,
    trace_narration_mentions,
    trace_projection,
)
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChanges,
    ExtractStoryTurnChangesRequest,
)
from story_game.application.llm import (
    ExtractionPromptSelectionResolver,
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    PromptPackageCatalog,
    TurnChangeCandidate,
    TurnExtractionRequest,
)
from story_game.application.story_prompt_sections import (
    TurnExtractionProjection,
    extraction_projection,
)
from story_game.application.story_turn_context_models import SelectedStoryTurnContext
from story_game.domain import GameState, StableId

from .excerpt import trim_excerpt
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
    name_list: int = 0
    """Entitäten, die nur als Namensliste (Handle, Name) im Ausschnitt stehen."""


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


PROMPTS = Path(__file__).parent / "prompts"


def prompt_text(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8").strip()


class _Reversed:
    """Gemeinsamer Ablauf von V1 und V2: eigener Prompt im Tool, ein Aufruf, Schema ``turn_changes``.

    Die Prompt-Option und die Direktiven des Pakets bleiben wie im Spiel; nur der
    Aufgabentext (``worldstate_extraction``) wird durch den Text des Tools ersetzt.
    """

    id = ""
    description = ""

    def prompt(self) -> str:
        raise NotImplementedError

    def excerpt(
        self, turn: TurnInput, projection: TurnExtractionProjection
    ) -> tuple[str, Excerpt, frozenset[str]]:
        """Weltausschnitt-Text, Kennzahlen und die voll sichtbaren Handles."""

        raise NotImplementedError

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome:
        projection = extraction_projection(turn.context)
        text, excerpt, visible = self.excerpt(turn, projection)
        narration = turn.turn.narration.strip()
        configuration = turn.state.configuration
        try:
            selection = ExtractionPromptSelectionResolver(services.catalog).resolve(
                configuration.prompt_package_id, configuration.prompt_package_version
            )
        except (KeyError, ValueError):
            return VariantOutcome([], excerpt, error="invalid_configuration")
        generation = services.resolver.resolve(GenerationTask.EXTRACTION)
        if isinstance(generation, Failure):
            return VariantOutcome([], excerpt, error=generation.error.kind.value)
        call = LLMGenerationCall(
            model_selection=generation.data.model_selection,
            generation_options=generation.data.generation_options,
            request=TurnExtractionRequest(
                system_prompts=(
                    self.prompt(),
                    selection.option.description,
                    *(directive.text for directive in selection.directives),
                ),
                narration=narration,
                world_state=text,
                language=configuration.language,
            ),
        )
        result = MeasuringExtractionPort(services.runner).extract(call)
        calls = services.runner.take()
        if isinstance(result, Failure):
            return VariantOutcome(calls, excerpt, error=result.error.kind.value)
        capture = CaptureDiagnostics()
        trace_evidence(capture, result.data, narration)
        return VariantOutcome(
            calls, excerpt, result.data, projection,
            evidence=evidence_of(capture), visible_handles=visible,
        )


def _full_handles(projection: TurnExtractionProjection) -> frozenset[str]:
    return frozenset(
        (*projection.entity_handles, *projection.link_handles, *projection.fact_handles)
    )


class V1(_Reversed):
    """Umgedreht: gleicher Ausschnitt wie V0, erst Ereignisse, dann Handles, dann Antwort."""

    id = "V1"
    description = "umgedreht (voller Ausschnitt, erst Ereignisse aus der Erzählung, 1 Aufruf)"

    def prompt(self) -> str:
        return prompt_text("v1.md")

    def excerpt(
        self, turn: TurnInput, projection: TurnExtractionProjection
    ) -> tuple[str, Excerpt, frozenset[str]]:
        capture = CaptureDiagnostics()
        trace_projection(capture, projection)
        trace_narration_mentions(capture, projection, turn.turn.narration.strip())
        return projection.text, excerpt_of(capture), _full_handles(projection)


class V2(_Reversed):
    """V1 mit zugeschnittenem Ausschnitt (Namenserkennung) und Namensliste der übrigen Entitäten."""

    id = "V2"
    description = "zugeschnitten (Namenserkennung + Namensliste der übrigen) mit V1-Prompt, 1 Aufruf"

    def prompt(self) -> str:
        return prompt_text("v1.md") + "\n\n" + prompt_text("v2_zusatz.md")

    def excerpt(
        self, turn: TurnInput, projection: TurnExtractionProjection
    ) -> tuple[str, Excerpt, frozenset[str]]:
        trimmed = trim_excerpt(
            turn.context, projection, turn.state.world, turn.turn.narration.strip()
        )
        excerpt = Excerpt(
            entities=len(trimmed.entities), links=len(trimmed.links), facts=len(trimmed.facts),
            truncated=projection.truncated, name_hits=trimmed.name_hits,
            name_list=len(trimmed.names),
        )
        return trimmed.text, excerpt, trimmed.visible


REGISTRY: dict[str, Variant] = {"V0": V0(), "V1": V1(), "V2": V2()}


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
    "REGISTRY", "Services", "TurnInput", "Variant", "VariantOutcome", "V0", "V1", "V2",
    "variants_from",
]
