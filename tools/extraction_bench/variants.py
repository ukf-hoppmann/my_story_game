"""Varianten der Extraktion als Registry.

Eine Variante ist: Ausschnitt-Bau + Prompt + Aufruffolge. Sie bekommt den
vorbereiteten Zug (Welt der Basisrevision, Extraktions-Ausschnitt des Spiels) und
liefert einen ``VariantOutcome``. Neue Varianten (V1–V3) kommen als weitere
Klasse mit Eintrag in ``REGISTRY`` dazu (V3 ist zweistufig); Messung, Freigabe-Prüfung, Vergleich,
Benchmarks und Report bleiben unverändert.

Vereinbarung für Varianten mit zugeschnittenem Ausschnitt: Die Handles bleiben
die der vollen Projektion des Spiels (``e3`` heißt in jeder Variante dieselbe
Entität), damit Ergebnisse vergleichbar und freigebbar sind; ``visible_handles``
nennt, welche davon die Variante gesehen hat.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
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
    ExtractStoryTurnChangesRequest,
    build_extract_story_turn_changes,
)
from story_game.application.llm import (
    ExtractionPromptSelectionResolver,
    LLMErrorKind,
    GenerationConfigurationResolver,
    GenerationTask,
    LLMGenerationCall,
    PromptPackageCatalog,
    TurnChangeCandidate,
    TurnExtractionRequest,
)
from story_game.application.select_extraction_excerpt import ExtractionExcerpt
from story_game.application.story_prompt_sections import (
    TurnExtractionProjection,
    extraction_projection,
)
from story_game.domain import GameState, StableId
from story_game.infrastructure.llm.openai_compatible import to_llm_error

from .english import EnglishCatalog, stale_sources
from .excerpt import trim_excerpt
from .model import CallRecord, MeasuringExtractionPort, ModelRunner
from .register import Event, build_events_request, build_register, events_text, parse_events
from .turns import StoredTurn


@dataclass(frozen=True, slots=True)
class TurnInput:
    """Alles, was eine Variante zu einem Zug braucht (schon geladen)."""

    turn: StoredTurn
    state: GameState
    selected: ExtractionExcerpt
    """Der Ausschnitt, den das Spiel für diesen Zug bildet."""
    player_input: str | None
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


@dataclass(frozen=True, slots=True)
class TwoStep:
    """Zahlen des ersten Schritts von V3 (textfrei)."""

    events: int
    handles: int
    """Verschiedene Handles, die Schritt 1 genannt hat."""
    unknown_handles: int
    """Davon solche, die nicht zum Register gehören (ignoriert)."""
    new_events: int
    register_entries: int


@dataclass(slots=True)
class VariantOutcome:
    calls: list[CallRecord]
    excerpt: Excerpt
    candidate: TurnChangeCandidate | None = None
    projection: TurnExtractionProjection | None = None
    error: str | None = None
    evidence: EvidenceCheck = field(default_factory=EvidenceCheck)
    visible_handles: frozenset[str] = frozenset()
    two_step: TwoStep | None = None
    wall_s: float | None = None
    """Gemessene Gesamtdauer, wenn die Aufrufe gleichzeitig liefen."""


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
    detailed = int(projection.get("detailed_count", 0))  # type: ignore[call-overload]
    return Excerpt(
        entities=detailed,
        name_list=int(projection.get("entity_count", 0)) - detailed,  # type: ignore[call-overload]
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
    parts = 1

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome:
        capture = CaptureDiagnostics()
        operation = build_extract_story_turn_changes(
            ExtractionPromptSelectionResolver(services.catalog),
            services.resolver,
            MeasuringExtractionPort(services.runner),
            capture,
            parts=self.parts,
        )
        started = time.perf_counter()
        result = operation.apply(
            ExtractStoryTurnChangesRequest(
                turn.state.world, turn.controlled, turn.state.configuration, turn.turn.narration
            )
        )
        wall_s = time.perf_counter() - started if self.parts > 1 else None
        calls = services.runner.take()
        excerpt = excerpt_of(capture)
        if isinstance(result, Failure):
            return VariantOutcome(calls, excerpt, error=result.error.kind.value, wall_s=wall_s)
        projection = result.data.projection
        visible = _full_handles(projection)
        return VariantOutcome(
            calls,
            excerpt,
            result.data.candidate,
            projection,
            evidence=evidence_of(capture),
            visible_handles=visible,
            wall_s=wall_s,
        )


class V4(V0):
    """Die geteilte Extraktion des Spiels: drei gleichzeitige Aufrufe (TASK-055)."""

    id = "V4"
    description = "geteilt wie im Spiel (Entitäten, Beziehungen, Fakten; 3 Aufrufe parallel)"
    parts = 3


class V5(V4):
    """V4 mit englischen Anweisungen; Welt, Erzählung, Schema und Ablauf bleiben.

    ``notices`` ist freiwillig: ``run`` nennt die Zeilen vor den Modellaufrufen.
    """

    id = "V5"
    description = "wie V4, Anweisungen auf Englisch (prompts/en)"

    def notices(self, turn: TurnInput, services: Services) -> list[str]:
        configuration = turn.state.configuration
        try:
            stale = stale_sources(
                services.catalog, configuration.prompt_package_id, configuration.prompt_package_version
            )
        except (KeyError, ValueError):
            return []  # der Lauf selbst meldet die ungültige Konfiguration
        if not stale:
            return []
        return [
            "Hinweis: Die deutschen Texte weichen vom Stand der Übersetzung für V5 ab: "
            + ", ".join(stale)
        ]

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome:
        return super().run(turn, replace(services, catalog=EnglishCatalog(services.catalog)))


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
        projection = extraction_projection(turn.selected)
        text, excerpt, visible = self.excerpt(turn, projection)
        return self.extract(turn, services, projection, text, excerpt, visible)

    def extract(
        self,
        turn: TurnInput,
        services: Services,
        projection: TurnExtractionProjection,
        text: str,
        excerpt: Excerpt,
        visible: frozenset[str],
        earlier: list[CallRecord] | None = None,
        two_step: TwoStep | None = None,
    ) -> VariantOutcome:
        """Der Aufruf mit dem Schema ``turn_changes``; ``earlier`` sind schon gemessene Aufrufe."""

        before = list(earlier or [])
        narration = turn.turn.narration.strip()
        configuration = turn.state.configuration
        try:
            selection = ExtractionPromptSelectionResolver(services.catalog).resolve(
                configuration.prompt_package_id, configuration.prompt_package_version
            )
        except (KeyError, ValueError):
            return VariantOutcome(before, excerpt, error="invalid_configuration", two_step=two_step)
        generation = services.resolver.resolve(GenerationTask.EXTRACTION)
        if isinstance(generation, Failure):
            return VariantOutcome(
                before, excerpt, error=generation.error.kind.value, two_step=two_step
            )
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
        calls = before + services.runner.take()
        if isinstance(result, Failure):
            return VariantOutcome(calls, excerpt, error=result.error.kind.value, two_step=two_step)
        capture = CaptureDiagnostics()
        trace_evidence(capture, result.data, narration)
        return VariantOutcome(
            calls, excerpt, result.data, projection,
            evidence=evidence_of(capture), visible_handles=visible, two_step=two_step,
        )


def _full_handles(projection: TurnExtractionProjection) -> frozenset[str]:
    return frozenset(
        (*projection.detailed_handles, *projection.link_handles, *projection.fact_handles)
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
            turn.selected, projection, turn.state.world, turn.turn.narration.strip(),
            turn.controlled,
        )
        excerpt = Excerpt(
            entities=len(trimmed.entities), links=len(trimmed.links), facts=len(trimmed.facts),
            truncated=projection.truncated, name_hits=trimmed.name_hits,
            name_list=len(trimmed.names),
        )
        return trimmed.text, excerpt, trimmed.visible


class V3(_Reversed):
    """Zweistufig: Register → Ereignisse mit Handles → Nachschlagen (ohne Modell) → Änderungen.

    Schritt 1 sieht nur das Register (Handle, Art, Name, Aliase). Das Nachschlagen
    nimmt die genannten Handles als zusätzliche Startpunkte des Zuschnitts von V2;
    unbekannte Handles werden ignoriert und gezählt. Schritt 2 ist V1/V2 mit der
    Ereignisliste im Abschnitt ``[events]``. Scheitert Schritt 1, ist der Lauf
    fehlgeschlagen, ohne Rückfall.
    """

    id = "V3"
    description = "zweistufig (Register → Ereignisse → Nachschlagen → Änderungen), 2 Aufrufe"

    def prompt(self) -> str:
        return prompt_text("v1.md") + "\n\n" + prompt_text("v3_schritt2.md")

    def step_one(
        self, turn: TurnInput, services: Services, projection: TurnExtractionProjection
    ) -> tuple[tuple[Event, ...] | None, str | None, list[CallRecord]]:
        """Ereignisse, Fehlerart und der Aufruf-Datensatz von Schritt 1."""

        generation = services.resolver.resolve(GenerationTask.EXTRACTION)
        if isinstance(generation, Failure):
            return None, generation.error.kind.value, []
        register = build_register(projection)
        narration = turn.turn.narration.strip()
        language = turn.state.configuration.language
        system = prompt_text("v3_schritt1.md")
        request = build_events_request(
            generation.data.model_selection.model_id,
            generation.data.generation_options.temperature,
            generation.data.generation_options.max_output_tokens,
            system, register, narration, language,
        )
        prompt = {
            "system_prompts": [system], "register": register, "narration": narration,
            "language": language,
        }
        response, failure, record = services.runner.complete(
            request, generation.data.model_selection.provider_id, "events", prompt
        )
        calls = services.runner.take()
        if response is None:
            if failure is None:
                return None, LLMErrorKind.CONFIGURATION.value, calls
            return None, to_llm_error(failure).kind.value, calls
        try:
            return parse_events(response.text), None, calls
        except ValueError as error:
            record.error_kind = "invalid_response"
            record.error_message = str(error)[:2000]
            return None, LLMErrorKind.INVALID_RESPONSE.value, calls

    def run(self, turn: TurnInput, services: Services) -> VariantOutcome:
        projection = extraction_projection(turn.selected)
        register_entries = len(projection.entity_handles)
        nothing = Excerpt()
        events, error, calls = self.step_one(turn, services, projection)
        if events is None:
            return VariantOutcome(
                calls, nothing, error=error, two_step=TwoStep(0, 0, 0, 0, register_entries)
            )
        named = list(dict.fromkeys(handle for event in events for handle in event.handles))
        known = [handle for handle in named if handle in projection.entity_handles]
        two_step = TwoStep(
            len(events), len(named), len(named) - len(known),
            sum(1 for event in events if event.new), register_entries,
        )
        trimmed = trim_excerpt(
            turn.selected, projection, turn.state.world, turn.turn.narration.strip(),
            turn.controlled,
            extra_seeds=[projection.entity_handles[handle] for handle in known],
        )
        excerpt = Excerpt(
            entities=len(trimmed.entities), links=len(trimmed.links), facts=len(trimmed.facts),
            truncated=projection.truncated, name_hits=trimmed.name_hits,
            name_list=len(trimmed.names),
        )
        text = trimmed.text + "\n\n" + events_text(events)
        return self.extract(
            turn, services, projection, text, excerpt, trimmed.visible, calls, two_step
        )


REGISTRY: dict[str, Variant] = {"V0": V0(), "V1": V1(), "V2": V2(), "V3": V3(), "V4": V4(), "V5": V5()}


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
    "REGISTRY", "Services", "TurnInput", "Variant", "VariantOutcome", "V0", "V1", "V2", "V3", "V4", "V5",
    "variants_from",
]
